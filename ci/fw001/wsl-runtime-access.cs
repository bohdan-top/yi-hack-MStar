using System;
using System.ComponentModel;
using System.Runtime.InteropServices;
using System.Security.Principal;

public static class Fw001WslCapability
{
    [DllImport("KernelBase.dll", CharSet = CharSet.Unicode, SetLastError = true)]
    [return: MarshalAs(UnmanagedType.Bool)]
    private static extern bool DeriveCapabilitySidsFromName(
        string name, out IntPtr groups, out uint groupCount,
        out IntPtr capabilities, out uint capabilityCount);

    [DllImport("Kernel32.dll")]
    private static extern IntPtr LocalFree(IntPtr memory);

    private static void FreeSids(IntPtr array, uint count)
    {
        if (array == IntPtr.Zero) return;
        for (int index = 0; index < count; index++)
            LocalFree(Marshal.ReadIntPtr(array, checked(index * IntPtr.Size)));
        LocalFree(array);
    }

    public static string WorkerSid()
    {
        IntPtr groups = IntPtr.Zero, capabilities = IntPtr.Zero;
        uint groupCount = 0, capabilityCount = 0;
        try
        {
            if (!DeriveCapabilitySidsFromName("vmWorkerProcess", out groups,
                out groupCount, out capabilities, out capabilityCount))
                throw new Win32Exception(Marshal.GetLastWin32Error());
            if (capabilityCount != 1 || capabilities == IntPtr.Zero)
                throw new InvalidOperationException("Unexpected capability result");
            return new SecurityIdentifier(Marshal.ReadIntPtr(capabilities)).Value;
        }
        finally
        {
            FreeSids(groups, groupCount);
            FreeSids(capabilities, capabilityCount);
        }
    }
}
