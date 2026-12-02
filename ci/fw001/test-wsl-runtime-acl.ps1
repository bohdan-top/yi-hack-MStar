[CmdletBinding()]
param([string]$TestRoot = 'E:\FirmwareBuild\temp')
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
. (Join-Path $PSScriptRoot 'host-checks.ps1')
$passed = 0
function Check([bool]$Condition, [string]$Name) {
    if (-not $Condition) { throw "FAILED: $Name after $script:passed checks" }
    $script:passed++
}
function Reject([scriptblock]$Action, [string]$Code) {
    $caught = $false
    try { & $Action | Out-Null } catch { $caught = $_.Exception.Message -ceq $Code }
    Check $caught $Code
}
$testParent = [IO.Path]::GetFullPath($TestRoot)
$testDir = Join-Path $testParent ('fw001-wsl-acl-test-' + [guid]::NewGuid().ToString('N'))
$null = New-Item -ItemType Directory -Path $testDir
try {
    $userSid = [Security.Principal.WindowsIdentity]::GetCurrent().User.Value
    $rootAcl = [Security.AccessControl.DirectorySecurity]::new()
    $rootAcl.SetOwner([Security.Principal.SecurityIdentifier]::new($userSid))
    $rootAcl.SetAccessRuleProtection($true, $false)
    $rootAcl.AddAccessRule([Security.AccessControl.FileSystemAccessRule]::new(
        [Security.Principal.SecurityIdentifier]::new($userSid), 'FullControl', 'ContainerInherit,ObjectInherit', 'None', 'Allow'))
    Set-Acl -LiteralPath $testDir -AclObject $rootAcl
    if (-not ('Fw001WslCapability' -as [type])) { Add-Type -Path (Join-Path $PSScriptRoot 'wsl-runtime-access.cs') }
    $workerSid = [Fw001WslCapability]::WorkerSid()
    Check ($workerSid -ceq 'S-1-15-3-1024-2268835264-3721307629-241982045-173645152-1490879176-104643441-2915960892-1612460704') 'Windows worker capability identity'
    Check ([Fw001WslCapability]::WorkerSid() -ceq $workerSid) 'repeat capability derivation'
    $vmSid = 'S-1-5-83-1-1-2-3-4'
    $vhd = Join-Path $testDir 'ext4.vhdx'
    $swap = Join-Path $testDir 'swap.vhdx'
    $access = @{ Paths = @($vhd, $swap); VmSid = $vmSid; CapabilitySid = $workerSid }
    function DiskAcl([string]$Extra, [string]$Owner = $userSid) {
        $acl = [Security.AccessControl.DirectorySecurity]::new()
        $acl.SetSecurityDescriptorSddlForm("O:$($Owner)D:P(A;;FA;;;$userSid)$Extra")
        return $acl
    }
    $valid = DiskAcl "(A;;FA;;;$vmSid)(A;;FA;;;$workerSid)"
    Assert-Fw001WslDiskAcl $valid $access
    Check $true 'explicit current VM and worker capability accepted on disk descriptor'
    Assert-Fw001WslDiskAcl (DiskAcl '') $access
    Check $true 'ordinary private disk descriptor accepted'
    Reject { Assert-Fw001PrivateAcl $valid } 'PRIVATE_PATH_ACL_REQUIRED'
    foreach ($extra in @(
        '(A;;FA;;;S-1-5-83-1-9-8-7-6)',
        '(A;;FA;;;S-1-15-3-1)',
        '(A;;FA;;;S-1-5-32-545)',
        '(A;;FA;;;S-1-5-11)',
        "(A;ID;FA;;;$vmSid)",
        "(A;OI;FA;;;$vmSid)",
        "(A;CI;FA;;;$workerSid)",
        "(A;CIIO;FA;;;$workerSid)",
        "(A;;FR;;;$vmSid)"
    )) { Reject { Assert-Fw001WslDiskAcl (DiskAcl $extra) $access } 'PRIVATE_PATH_ACL_REQUIRED' }
    Reject { Assert-Fw001WslDiskAcl (DiskAcl '' 'S-1-5-11') $access } 'PRIVATE_PATH_ACL_REQUIRED'
    $nullAcl = [Security.AccessControl.FileSecurity]::new()
    $nullAcl.SetSecurityDescriptorSddlForm("O:$($userSid)D:NO_ACCESS_CONTROL")
    Reject { Assert-Fw001WslDiskAcl $nullAcl $access } 'PRIVATE_PATH_ACL_REQUIRED'
    foreach ($path in @($vhd, $swap)) {
        'synthetic disk fixture' | Set-Content -LiteralPath $path
        Set-Acl -LiteralPath $path -AclObject $valid
        Assert-Fw001WslDiskPath $path $testDir $access
        Check $true 'exact configured leaf accepted'
        Reject { Assert-Fw001PrivatePath $path $testDir } 'PRIVATE_PATH_ACL_REQUIRED'
    }
    $other = Join-Path $testDir 'input.tar'
    'fixture' | Set-Content -LiteralPath $other
    Set-Acl -LiteralPath $other -AclObject $valid
    Reject { Assert-Fw001WslDiskPath $other $testDir $access } 'WSL_DISK_SCOPE_REQUIRED'
    Reject { Assert-Fw001PrivatePath $other $testDir } 'PRIVATE_PATH_ACL_REQUIRED'
    $broadParent = Join-Path $testDir 'broad-parent'
    $null = New-Item -ItemType Directory -Path $broadParent
    $broadParentAcl = Get-Acl -LiteralPath $broadParent
    $broadParentAcl.AddAccessRule([Security.AccessControl.FileSystemAccessRule]::new(
        [Security.Principal.SecurityIdentifier]::new('S-1-5-11'), 'Read', 'Allow'))
    Set-Acl -LiteralPath $broadParent -AclObject $broadParentAcl
    $nestedVhd = Join-Path $broadParent 'ext4.vhdx'
    'fixture' | Set-Content -LiteralPath $nestedVhd
    $access.Paths += $nestedVhd
    Reject { Assert-Fw001WslDiskPath $nestedVhd $testDir $access } 'PRIVATE_PATH_ACL_REQUIRED'
    $config = Join-Path $testDir '.wslconfig'
    "[wsl2]`nswapFile=$($swap.Replace('\', '\\'))" | Set-Content -LiteralPath $config
    Check ((Assert-Fw001SwapPlacement $config $testDir $access) -like 'data-root*') 'configured runtime swap accepted'
    Reject { Assert-Fw001SwapPlacement $config $testDir } 'PRIVATE_PATH_ACL_REQUIRED'
    "[wsl2]`nswapFile=$($other.Replace('\', '\\'))" | Set-Content -LiteralPath $config
    Reject { Assert-Fw001SwapPlacement $config $testDir $access } 'WSL_DISK_SCOPE_REQUIRED'
    "[wsl2]`nswap=0" | Set-Content -LiteralPath $config
    Check ($null -eq (Get-Fw001SwapPath $config $testDir)) 'disabled swap has no exception path'
    Check ((ConvertFrom-Fw001WslVmId @('251CE695-95A4-40F5-98C4-C9AC1D0E541C') 0) -ceq '251ce695-95a4-40f5-98c4-c9ac1d0e541c') 'single GUID accepted'
    Reject { ConvertFrom-Fw001WslVmId @() 0 } 'WSL_VM_IDENTITY_REQUIRED'
    Reject { ConvertFrom-Fw001WslVmId @('bad') 0 } 'WSL_VM_IDENTITY_REQUIRED'
    Reject { ConvertFrom-Fw001WslVmId @('00000000-0000-0000-0000-000000000000') 0 } 'WSL_VM_IDENTITY_REQUIRED'
    Reject { ConvertFrom-Fw001WslVmId @('251CE695-95A4-40F5-98C4-C9AC1D0E541C') 1 } 'WSL_VM_IDENTITY_REQUIRED'
    Reject { ConvertFrom-Fw001WslVmId @('251CE695-95A4-40F5-98C4-C9AC1D0E541C', '251CE695-95A4-40F5-98C4-C9AC1D0E541C') 0 } 'WSL_VM_IDENTITY_REQUIRED'
    Reject { ConvertFrom-Fw001WslVmId @("251CE695-95A4-40F5-98C4-C9AC1D0E541C`nextra") 0 } 'WSL_VM_IDENTITY_REQUIRED'
    Write-Host "PASS: $passed WSL runtime ACL checks; synthetic fixtures only."
} finally {
    $full = Assert-Fw001DataPath $testDir $testParent
    if ((Split-Path -Parent $full) -ine $testParent -or (Split-Path -Leaf $full) -notmatch '^fw001-wsl-acl-test-[a-f0-9]{32}$') {
        throw 'UNSAFE_TEST_CLEANUP_TARGET'
    }
    Remove-Item -LiteralPath $full -Recurse -Force
}
