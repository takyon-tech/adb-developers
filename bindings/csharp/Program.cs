using System;
using System.Runtime.InteropServices;

internal static class Program
{
    [StructLayout(LayoutKind.Sequential)]
    struct Options
    {
        public UIntPtr Size;
        public IntPtr LicenseFile;
        public IntPtr PrincipalToken;
        public IntPtr Tenant;
        public IntPtr Subject;
        public IntPtr Roles;
    }

    [DllImport("ava", CallingConvention = CallingConvention.Cdecl)]
    static extern IntPtr ava_session_open_v2(ref Options opts, out int status);
    [DllImport("ava", CallingConvention = CallingConvention.Cdecl)]
    static extern void ava_session_close(IntPtr db);
    [DllImport("ava", CallingConvention = CallingConvention.Cdecl)]
    static extern IntPtr ava_select(IntPtr db, [MarshalAs(UnmanagedType.LPUTF8Str)] string sql, out int status);
    [DllImport("ava", CallingConvention = CallingConvention.Cdecl)]
    static extern int ava_result_nrows(IntPtr result);
    [DllImport("ava", CallingConvention = CallingConvention.Cdecl)]
    static extern void ava_result_free(IntPtr result);

    public static int CountResultRows(string sql)
    {
        var opts = new Options {
            Size = (UIntPtr)Marshal.SizeOf<Options>(),
            PrincipalToken = Marshal.StringToCoTaskMemUTF8(Environment.GetEnvironmentVariable("AVA_PRINCIPAL_TOKEN"))
        };
        IntPtr db = IntPtr.Zero, result = IntPtr.Zero;
        try {
            db = ava_session_open_v2(ref opts, out var status);
            if (db == IntPtr.Zero) throw new InvalidOperationException($"Session open failed ({status})");
            result = ava_select(db, sql, out status);
            if (result == IntPtr.Zero || status != 0) throw new InvalidOperationException($"Query failed ({status})");
            return ava_result_nrows(result);
        } finally {
            if (result != IntPtr.Zero) ava_result_free(result);
            if (db != IntPtr.Zero) ava_session_close(db);
            if (opts.PrincipalToken != IntPtr.Zero) Marshal.ZeroFreeCoTaskMemUTF8(opts.PrincipalToken);
        }
    }

    static void Main()
    {
        int rows = CountResultRows("SELECT 7 AS n");
        if (rows != 1) throw new InvalidOperationException("Expected one row");
        Console.WriteLine($"ADB returned {rows} row");
    }
}
