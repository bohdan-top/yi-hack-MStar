# Shared, side-effect-free Windows path checks for the FW-001 host runner.
Set-StrictMode -Version Latest

function ConvertFrom-Fw001WslBasePath([string]$Path) {
    if ($Path.StartsWith('\\?\', [StringComparison]::Ordinal)) { return $Path.Substring(4) }
    return $Path
}

function Assert-Fw001DataPath([string]$Path, [string]$DataRoot) {
    # Relative, UNC and device paths can select another filesystem unexpectedly.
    if ($Path -notmatch '^[A-Za-z]:[\\/]' -or $DataRoot -notmatch '^[A-Za-z]:[\\/]') {
        throw 'PATH_NOT_LOCAL_ABSOLUTE'
    }
    $full = [IO.Path]::GetFullPath($Path)
    $root = [IO.Path]::GetFullPath($DataRoot).TrimEnd('\', '/')
    if ($full -ine $root -and -not $full.StartsWith($root + '\', [StringComparison]::OrdinalIgnoreCase)) {
        throw 'PATH_OUTSIDE_DATA_ROOT'
    }
    $ancestor = $full
    while ($ancestor) {
        if ((Test-Path -LiteralPath $ancestor) -and
            ((Get-Item -LiteralPath $ancestor -Force).Attributes -band [IO.FileAttributes]::ReparsePoint)) {
            throw 'PATH_REPARSE_POINT'
        }
        $parent = Split-Path -Parent $ancestor
        if ($parent -eq $ancestor) { break }
        $ancestor = $parent
    }
    return $full
}

function Assert-Fw001PrivateAcl([Security.AccessControl.FileSystemSecurity]$Acl) {
    $trusted = @([Security.Principal.WindowsIdentity]::GetCurrent().User.Value, 'S-1-5-18', 'S-1-5-32-544')
    $owner = $Acl.GetOwner([Security.Principal.SecurityIdentifier])
    if ($null -eq $owner -or $owner.Value -notin $trusted) { throw 'PRIVATE_PATH_ACL_REQUIRED' }
    foreach ($rule in $Acl.GetAccessRules($true, $true, [Security.Principal.SecurityIdentifier])) {
        if ($rule.AccessControlType -eq [Security.AccessControl.AccessControlType]::Allow -and
            $rule.IdentityReference.Value -notin $trusted) { throw 'PRIVATE_PATH_ACL_REQUIRED' }
    }
}

function Assert-Fw001PrivatePath([string]$Path, [string]$DataRoot) {
    $current = Assert-Fw001DataPath $Path $DataRoot
    $root = [IO.Path]::GetFullPath($DataRoot).TrimEnd('\', '/')
    while ($true) {
        if (Test-Path -LiteralPath $current) {
            Assert-Fw001PrivateAcl (Get-Acl -LiteralPath $current)
        }
        if ($current.TrimEnd('\', '/') -ieq $root) { break }
        $current = Split-Path -Parent $current
    }
}

function Assert-Fw001PrivateInputs([string]$LockFile, [string]$Inputs, [string]$DataRoot) {
    $lock = Get-Content -LiteralPath $LockFile -Raw | ConvertFrom-Json
    foreach ($entry in $lock.files) {
        if ($entry.path -isnot [string] -or -not $entry.path) { throw 'INPUT_LOCK_FORMAT_ERROR' }
        $file = Assert-Fw001DataPath (Join-Path $Inputs $entry.path) $Inputs
        Assert-Fw001PrivatePath $file $DataRoot
    }
}

function ConvertFrom-Fw001WslVmId([string[]]$Output, [int]$ExitCode) {
    if ($ExitCode -ne 0 -or @($Output).Count -ne 1 -or
        $Output[0] -cnotmatch '^[0-9A-Fa-f]{8}(-[0-9A-Fa-f]{4}){3}-[0-9A-Fa-f]{12}$' -or
        [guid]$Output[0] -eq [guid]::Empty) { throw 'WSL_VM_IDENTITY_REQUIRED' }
    return $Output[0].ToLowerInvariant()
}

function Get-Fw001WslRuntimeAccess([string[]]$DiskPaths, [string]$DataRoot, [string]$PrivateLog) {
    $paths = @()
    foreach ($path in $DiskPaths) {
        $full = Assert-Fw001DataPath $path $DataRoot
        Assert-Fw001PrivatePath (Split-Path -Parent $full) $DataRoot
        if ((Test-Path -LiteralPath $full) -and -not (Test-Path -LiteralPath $full -PathType Leaf)) {
            throw 'PRIVATE_PATH_ACL_REQUIRED'
        }
        $paths += $full
    }
    try {
        $output = @(& (Join-Path $env:SystemRoot 'System32/wsl.exe') --system --exec /usr/bin/wslinfo --vm-id 2>> $PrivateLog)
        $vmId = ConvertFrom-Fw001WslVmId $output $LASTEXITCODE
        $vmSid = [Security.Principal.NTAccount]::new('NT VIRTUAL MACHINE', $vmId).
            Translate([Security.Principal.SecurityIdentifier]).Value
        if ($vmSid -cnotmatch '^S-1-5-83-1-\d+-\d+-\d+-\d+$') { throw 'WSL_VM_IDENTITY_REQUIRED' }
        if (-not ('Fw001WslCapability' -as [type])) {
            Add-Type -Path (Join-Path $PSScriptRoot 'wsl-runtime-access.cs')
        }
        return @{ Paths = $paths; VmSid = $vmSid; CapabilitySid = [Fw001WslCapability]::WorkerSid() }
    } catch { throw 'WSL_VM_IDENTITY_REQUIRED' }
}

function Assert-Fw001WslDiskAcl([Security.AccessControl.FileSystemSecurity]$Acl, [hashtable]$RuntimeAccess) {
    $trusted = @([Security.Principal.WindowsIdentity]::GetCurrent().User.Value, 'S-1-5-18', 'S-1-5-32-544')
    $owner = $Acl.GetOwner([Security.Principal.SecurityIdentifier])
    if ($null -eq $owner -or $owner.Value -notin $trusted) { throw 'PRIVATE_PATH_ACL_REQUIRED' }
    foreach ($rule in $Acl.GetAccessRules($true, $true, [Security.Principal.SecurityIdentifier])) {
        if ($rule.AccessControlType -ne [Security.AccessControl.AccessControlType]::Allow -or
            $rule.IdentityReference.Value -in $trusted) { continue }
        if ($rule.IdentityReference.Value -notin @($RuntimeAccess.VmSid, $RuntimeAccess.CapabilitySid) -or
            $rule.IsInherited -or $rule.InheritanceFlags -ne [Security.AccessControl.InheritanceFlags]::None -or
            $rule.PropagationFlags -ne [Security.AccessControl.PropagationFlags]::None -or
            $rule.FileSystemRights -ne [Security.AccessControl.FileSystemRights]::FullControl) {
            throw 'PRIVATE_PATH_ACL_REQUIRED'
        }
    }
}

function Assert-Fw001WslDiskPath([string]$Path, [string]$DataRoot, [hashtable]$RuntimeAccess) {
    $full = Assert-Fw001DataPath $Path $DataRoot
    if ($full -notin $RuntimeAccess.Paths) { throw 'WSL_DISK_SCOPE_REQUIRED' }
    Assert-Fw001PrivatePath (Split-Path -Parent $full) $DataRoot
    if (Test-Path -LiteralPath $full) {
        if (-not (Test-Path -LiteralPath $full -PathType Leaf)) { throw 'PRIVATE_PATH_ACL_REQUIRED' }
        Assert-Fw001WslDiskAcl (Get-Acl -LiteralPath $full) $RuntimeAccess
    }
}

function Get-Fw001SwapPath([string]$ConfigPath, [string]$DataRoot) {
    # Read only. Applying a changed .wslconfig requires an explicitly approved VM restart.
    if (-not (Test-Path -LiteralPath $ConfigPath -PathType Leaf)) { throw 'WSL_SWAP_APPROVAL_REQUIRED' }
    $section = ''
    $settings = @{}
    foreach ($line in Get-Content -LiteralPath $ConfigPath) {
        $line = $line.Trim()
        if (-not $line -or $line.StartsWith('#') -or $line.StartsWith(';')) { continue }
        if ($line -match '^\[([^\]]+)\]$') { $section = $Matches[1]; continue }
        if ($section -ieq 'wsl2' -and $line -match '^([^=]+)=(.*)$') {
            $key = $Matches[1].Trim()
            if ($settings.ContainsKey($key)) { throw 'WSL_CONFIG_DUPLICATE_KEY' }
            $settings[$key] = $Matches[2].Trim()
        }
    }
    if ($settings.ContainsKey('swap') -and $settings['swap'] -eq '0') { return $null }
    if (-not $settings.ContainsKey('swapFile')) { throw 'WSL_SWAP_APPROVAL_REQUIRED' }
    # WSL configuration uses doubled backslashes in Windows paths.
    $swapPath = $settings['swapFile'].Replace('\\', '\')
    $null = Assert-Fw001DataPath $swapPath $DataRoot
    return $swapPath
}

function Assert-Fw001SwapPlacement([string]$ConfigPath, [string]$DataRoot, [hashtable]$RuntimeAccess) {
    $swapPath = Get-Fw001SwapPath $ConfigPath $DataRoot
    if ($null -eq $swapPath) { return 'disabled in configuration; effective VM state requires verification' }
    if ($null -ne $RuntimeAccess) { Assert-Fw001WslDiskPath $swapPath $DataRoot $RuntimeAccess }
    else { Assert-Fw001PrivatePath $swapPath $DataRoot }
    return 'data-root swap configured; effective VM state requires verification'
}

function Get-Fw001PublicProgress([string]$Line) {
    # Only fixed messages authored by the reviewed runner may reach the console.
    $allowed = @('[FW-001] verify/cache inputs', '[FW-001] FW-008 private preflight',
        '[FW-001] primary offline build', '[FW-001] independent offline repeat build',
        '[FW-001] targeted module diagnostic',
        '[FW-001] firmware artifact validation', '[FW-001] artifact validation PASS')
    if ($allowed -ccontains $Line) { return $Line }
}
