#!/usr/bin/env python3
"""Remove the mission-based MaxPlayers clamp from os.exe.

Target virtual address: 0x14012E9E5
Original bytes: 0F 4F C8   (CMOVG ECX,EAX)
Patched bytes:  90 90 90   (NOP x3)

With the clamp removed, the value supplied through /maxplayers is written
back to the server configuration instead of being reduced to
mission_max_players + 1.

Usage:
    python patch_os_maxplayers.py [os.exe]

If no path is given, os.exe in the current directory is used.
"""

import hashlib
import os
import struct
import sys

TARGET_VA = 0x14012E9E5
ORIGINAL = b"\x0f\x4f\xc8"
PATCHED = b"\x90\x90\x90"


def md5(data):
    return hashlib.md5(bytes(data)).hexdigest().upper()


def parse_sections(data):
    if data[:2] != b"MZ":
        raise ValueError("not a PE file (missing MZ)")
    e_lfanew = struct.unpack_from("<I", data, 0x3C)[0]
    if data[e_lfanew:e_lfanew + 4] != b"PE\0\0":
        raise ValueError("not a PE file (missing PE signature)")
    coff = e_lfanew + 4
    number_of_sections = struct.unpack_from("<H", data, coff + 2)[0]
    size_of_optional_header = struct.unpack_from("<H", data, coff + 16)[0]
    opt = coff + 20
    magic = struct.unpack_from("<H", data, opt)[0]
    if magic == 0x20B:
        image_base = struct.unpack_from("<Q", data, opt + 24)[0]
    elif magic == 0x10B:
        image_base = struct.unpack_from("<I", data, opt + 28)[0]
    else:
        raise ValueError("unknown optional header magic 0x%X" % magic)
    sections = []
    table = opt + size_of_optional_header
    for i in range(number_of_sections):
        s = table + i * 40
        name = data[s:s + 8].rstrip(b"\0").decode("ascii", "replace")
        virtual_size, virtual_address, raw_size, raw_ptr = struct.unpack_from("<IIII", data, s + 8)
        sections.append((name, virtual_address, max(virtual_size, raw_size), raw_ptr))
    return image_base, sections


def va_to_offset(data, va):
    image_base, sections = parse_sections(data)
    rva = va - image_base
    for name, virtual_address, span, raw_ptr in sections:
        if virtual_address <= rva < virtual_address + span:
            return rva - virtual_address + raw_ptr, name, image_base
    raise ValueError("VA 0x%X (RVA 0x%X) is not in any section" % (va, rva))


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else "os.exe"
    if not os.path.isfile(path):
        print("找不到文件:", path)
        return 1

    data = bytearray(open(path, "rb").read())
    print("文件:", os.path.abspath(path))
    print("大小:", len(data))
    print("MD5 (修改前):", md5(data))

    offset, section, image_base = va_to_offset(data, TARGET_VA)
    print("映像基址: 0x%X" % image_base)
    print("目标 VA: 0x%X" % TARGET_VA)
    print("所在节: %s" % section)
    print("文件偏移: 0x%X" % offset)

    current = bytes(data[offset:offset + len(ORIGINAL)])
    print("当前字节:", current.hex(" ").upper())

    if current == PATCHED:
        print("已经是补丁状态，无需修改")
        return 0
    if current != ORIGINAL:
        print("原始字节不匹配，未修改")
        return 2

    backup = path + ".bak"
    if not os.path.exists(backup):
        open(backup, "wb").write(data)
        print("已备份:", os.path.abspath(backup))

    data[offset:offset + len(PATCHED)] = PATCHED
    open(path, "wb").write(data)
    print("已写入:", bytes(data[offset:offset + len(PATCHED)]).hex(" ").upper())
    print("MD5 (修改后):", md5(data))
    return 0


if __name__ == "__main__":
    sys.exit(main())
