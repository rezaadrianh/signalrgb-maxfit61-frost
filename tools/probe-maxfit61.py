import ctypes as c
from ctypes import wintypes as w
import re
import subprocess
import sys
import time


def bind(dll, name, result, *arguments):
    function = getattr(dll, name)
    function.restype = result
    function.argtypes = arguments
    return function


kernel = c.WinDLL('kernel32', use_last_error=True)
hid = c.WinDLL('hid', use_last_error=True)
open_device = bind(kernel, 'CreateFileW', w.HANDLE, w.LPCWSTR, w.DWORD, w.DWORD, c.c_void_p,
                   w.DWORD, w.DWORD, w.HANDLE)
close = bind(kernel, 'CloseHandle', w.BOOL, w.HANDLE)
get_preparsed = bind(hid, 'HidD_GetPreparsedData', c.c_ubyte, w.HANDLE, c.POINTER(c.c_void_p))
free_preparsed = bind(hid, 'HidD_FreePreparsedData', c.c_ubyte, c.c_void_p)
get_caps = bind(hid, 'HidP_GetCaps', c.c_long, c.c_void_p, c.POINTER(c.c_ushort))
get_product = bind(hid, 'HidD_GetProductString', c.c_ubyte, w.HANDLE, c.c_void_p, w.ULONG)
set_feature = bind(hid, 'HidD_SetFeature', c.c_ubyte, w.HANDLE, c.c_void_p, w.ULONG)
get_feature = bind(hid, 'HidD_GetFeature', c.c_ubyte, w.HANDLE, c.c_void_p, w.ULONG)


def send_report(handle, payload, checksum_index):
    packet = bytearray(65)
    packet[1:1 + len(payload)] = payload
    packet[checksum_index] = 255 - (sum(payload) & 255)
    request = c.create_string_buffer(bytes(packet), len(packet))
    if not set_feature(handle, request, len(request)):
        raise c.WinError(c.get_last_error())


def read_setting(handle, opcode):
    send_report(handle, [opcode], 8)
    time.sleep(0.04)
    result = read_feature(handle)
    print(f'  GET 0x{opcode:02X}: {result[:12].hex(" ")}')
    return result


def read_feature(handle):
    reply = c.create_string_buffer(65)
    if not get_feature(handle, reply, len(reply)):
        raise c.WinError(c.get_last_error())
    return reply.raw


def test_edge(handle, info, main, edge):
    assert info[1:6] == b'\x8f\x60\x02\x00\x00', 'Unexpected MAXFIT61 model ID'
    assert main[1] == 0x87 and main[2] == 0x15, 'Original direct lighting mode was not active'
    assert edge[1] == 0x88 and edge[2] <= 5, 'Could not save original side lighting settings'
    original = edge[2:9]
    blue = bytes([1, 4, 4, 7, 0, 38, 200])
    try:
        send_report(handle, [0x08, *blue], 9)
        time.sleep(0.5)
        assert read_setting(handle, 0x88)[2:9] == blue, 'Blue side color did not round trip'
        assert read_setting(handle, 0x87)[2:9] == main[2:9], 'Side color changed the main lighting setting'
        send_report(handle, [0x0e, 255, 68, 0], 8)
        time.sleep(0.05)
        assert read_setting(handle, 0x88)[2:9] == blue, 'Main color changed the side setting'
        print('Verified independent RGB settings and fixed blue on the side zone.')
    finally:
        send_report(handle, [0x08, *original], 9)
        time.sleep(0.5)
        assert read_setting(handle, 0x88)[2:9] == original, 'Original side settings did not round trip'
        print('Restored original side settings.')


def restore_edge(handle, info, edge):
    assert info[1:6] == b'\x8f\x60\x02\x00\x00', 'Unexpected MAXFIT61 model ID'
    assert edge[1] == 0x88, 'Could not read side lighting settings'
    original = bytes([1, 3, 4, 1, 255, 255, 255])
    if edge[2:9] != original:
        send_report(handle, [0x08, *original], 9)
        time.sleep(2.5)
        assert read_setting(handle, 0x88)[2:9] == original, 'Original side settings did not round trip'
    print('Verified original side settings.')


def match_edge(handle, info, edge, color):
    assert info[1:6] == b'\x8f\x60\x02\x00\x00', 'Unexpected MAXFIT61 model ID'
    assert edge[1] == 0x88, 'Could not read side lighting settings'
    proposed = bytes([1 if any(color) else 0, edge[3], edge[4] or 4, 7, *color])
    if edge[2:9] != proposed:
        time.sleep(0.6)
        send_report(handle, [0x08, *proposed], 9)
        time.sleep(2.5)
        assert read_setting(handle, 0x88)[2:9] == proposed, 'Matched side settings did not round trip'
    print(f'Verified casing color #{color.hex().upper()}')


def inspect(path):
    handle = open_device(path, 0xc0000000, 3, None, 3, 0, None)
    if handle == c.c_void_p(-1).value:
        handle = open_device(path, 0, 3, None, 3, 0, None)
    if handle == c.c_void_p(-1).value:
        return
    data = c.c_void_p()
    try:
        product = c.create_unicode_buffer(128)
        if not get_product(handle, product, c.sizeof(product)) or product.value != 'Maxfit61 Mechanical Keyboard':
            return
        if not get_preparsed(handle, c.byref(data)):
            raise c.WinError(c.get_last_error())
        caps = (c.c_ushort * 32)()
        if get_caps(data, caps) != 0x110000:
            raise RuntimeError('HidP_GetCaps failed')
        usage, page, input_size, output_size, feature_size = caps[:5]
        endpoint = path.split('#')[1]
        if '--live-color' not in sys.argv:
            print(f'{endpoint}: {page:04X}:{usage:04X}, input={input_size}, output={output_size}, feature={feature_size}')
        if feature_size == 65:
            if '--live-color' in sys.argv:
                frame = read_feature(handle)
                if frame[1] != 0x0e:
                    raise RuntimeError(f'Expected a live RGB frame, found 0x{frame[1]:02X}')
                print(frame[2:5].hex().upper())
                return
            info, main, edge = (read_setting(handle, opcode) for opcode in (0x8f, 0x87, 0x88))
            if '--test-side' in sys.argv:
                test_edge(handle, info, main, edge)
            if '--restore-side' in sys.argv:
                restore_edge(handle, info, edge)
            if '--match-side' in sys.argv:
                color = bytes.fromhex(sys.argv[sys.argv.index('--match-side') + 1])
                assert len(color) == 3
                match_edge(handle, info, edge, color)
    finally:
        if data:
            free_preparsed(data)
        close(handle)


if __name__ == '__main__':
    interfaces = subprocess.check_output(['pnputil', '/enum-interfaces', '/enabled'], text=True)
    paths = re.findall(r'\\\\\?\\HID#VID_3151&PID_4003&MI_[01][01](?:&Col\d+)?#[^\s]+', interfaces, re.I)
    for path in sorted(set(paths)):
        if '{4d1e55b2-f16f-11cf-88cb-001111000030}' in path.lower():
            inspect(path)
