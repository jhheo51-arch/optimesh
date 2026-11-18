"""Create new secret files with owner-only permissions before writing any bytes."""
import os


def _windows_private_fd(path):
    import ctypes as c
    from ctypes import wintypes as w
    import msvcrt

    kernel = c.WinDLL('kernel32', use_last_error=True)
    security = c.WinDLL('advapi32', use_last_error=True)

    def bind(dll, name, result, *arguments):
        function = getattr(dll, name)
        function.restype, function.argtypes = result, arguments
        return function

    class SecurityAttributes(c.Structure):
        _fields_ = [('length', w.DWORD), ('descriptor', w.LPVOID), ('inherit', w.BOOL)]

    current_process = bind(kernel, 'GetCurrentProcess', w.HANDLE)
    close = bind(kernel, 'CloseHandle', w.BOOL, w.HANDLE)
    free = bind(kernel, 'LocalFree', w.LPVOID, w.LPVOID)
    open_token = bind(security, 'OpenProcessToken', w.BOOL, w.HANDLE, w.DWORD, c.POINTER(w.HANDLE))
    token_info = bind(security, 'GetTokenInformation', w.BOOL, w.HANDLE, c.c_int, w.LPVOID, w.DWORD, c.POINTER(w.DWORD))
    sid_string = bind(security, 'ConvertSidToStringSidW', w.BOOL, w.LPVOID, c.POINTER(w.LPWSTR))
    descriptor_from_string = bind(security, 'ConvertStringSecurityDescriptorToSecurityDescriptorW', w.BOOL, w.LPCWSTR, w.DWORD, c.POINTER(w.LPVOID), c.POINTER(w.DWORD))
    create = bind(kernel, 'CreateFileW', w.HANDLE, w.LPCWSTR, w.DWORD, w.DWORD, c.POINTER(SecurityAttributes), w.DWORD, w.DWORD, w.HANDLE)
    volume_info = bind(kernel, 'GetVolumeInformationByHandleW', w.BOOL, w.HANDLE, w.LPWSTR, w.DWORD, c.POINTER(w.DWORD), c.POINTER(w.DWORD), c.POINTER(w.DWORD), w.LPWSTR, w.DWORD)

    token, text_sid, descriptor = w.HANDLE(), w.LPWSTR(), w.LPVOID()
    handle = None
    try:
        if not open_token(current_process(), 0x0008, c.byref(token)):  # TOKEN_QUERY
            raise c.WinError(c.get_last_error())
        size = w.DWORD()
        token_info(token, 1, None, 0, c.byref(size))  # TokenUser
        if c.get_last_error() != 122:  # ERROR_INSUFFICIENT_BUFFER
            raise c.WinError(c.get_last_error())
        info = c.create_string_buffer(size.value)
        if not token_info(token, 1, info, size, c.byref(size)):
            raise c.WinError(c.get_last_error())
        # TOKEN_USER begins with SID_AND_ATTRIBUTES, whose first field is PSID.
        if not sid_string(c.cast(info, c.POINTER(w.LPVOID))[0], c.byref(text_sid)):
            raise c.WinError(c.get_last_error())
        sid = text_sid.value
        # Explicit user owner and protected DACL: no inherited users/groups.
        if not descriptor_from_string(f'O:{sid}D:P(A;;FA;;;{sid})', 1, c.byref(descriptor), None):
            raise c.WinError(c.get_last_error())
        attributes = SecurityAttributes(c.sizeof(SecurityAttributes), descriptor, False)
        handle = create(os.path.abspath(path), 0x40000000, 0, c.byref(attributes), 1, 0x80, None)
        if handle == w.HANDLE(-1).value:  # CREATE_NEW never overwrites an existing path.
            handle = None
            raise c.WinError(c.get_last_error())
        flags = w.DWORD()
        if not volume_info(handle, None, 0, None, None, c.byref(flags), None, 0):
            raise c.WinError(c.get_last_error())
        if not flags.value & 0x00000008:  # FILE_PERSISTENT_ACLS
            raise PermissionError('Secret files require a filesystem with persistent ACLs')
        fd = msvcrt.open_osfhandle(handle, os.O_WRONLY | os.O_BINARY)
        handle = None  # fd now owns the native handle.
        return fd
    finally:
        if handle is not None:
            close(handle)
        if descriptor:
            free(descriptor)
        if text_sid:
            free(c.cast(text_sid, w.LPVOID))
        if token:
            close(token)


def write_private_bytes(path, body):
    fd = (_windows_private_fd(path) if os.name == 'nt' else
          os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600))
    with os.fdopen(fd, 'wb') as output:
        output.write(body)
