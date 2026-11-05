"""
Copyright (C) 2026 Julian Metzler

This program is free software: you can redistribute it and/or modify
it under the terms of the GNU General Public License as published by
the Free Software Foundation, either version 3 of the License, or
(at your option) any later version.

This program is distributed in the hope that it will be useful,
but WITHOUT ANY WARRANTY; without even the implied warranty of
MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
GNU General Public License for more details.

You should have received a copy of the GNU General Public License
along with this program.  If not, see <http://www.gnu.org/licenses/>.
"""


def debug_print_generic(debug, *args, **kwargs):
    if debug:
        print(*args, **kwargs)

def debug_hex(message, readable_ascii = False, readable_ctrl = False):
    """
    Turn a message into a readable form
    """

    CTRL_CHARS = {
        0x02: "STX",
        0x03: "ETX",
        0x04: "EOT",
        0x05: "ENQ",
        0x10: "DLE",
        0x15: "NAK",
        0x17: "ETB"
    }

    result = []
    for byte in message:
        if readable_ctrl and byte in CTRL_CHARS:
            result.append(CTRL_CHARS[byte])
        elif readable_ascii and byte not in range(0, 32) and byte != 127:
            result.append(chr(byte))
        else:
            result.append(f"{byte:02X}")
    return " ".join(result)

def debug_message_verbose(message, readable_ascii = False, readable_ctrl = False):
    """
    Debug a message, printing it out as readable as possible,
    with a hex representation below.
    Also print it out in a copyable form, at least if it's printable.
    """

    CTRL_CHARS = {
        0x02: "STX",
        0x03: "ETX",
        0x04: "EOT",
        0x05: "ENQ",
        0x10: "DLE",
        0x15: "NAK",
        0x17: "ETB"
    }

    readable_chars = []
    readable_chars_compact = []
    hex_chars = []
    for byte in message:
        hex_byte = f"{byte:02X}"
        if readable_ctrl and byte in CTRL_CHARS:
            readable_chars.append(CTRL_CHARS[byte])
            readable_chars_compact.append(CTRL_CHARS[byte])
            hex_chars.append(f"{hex_byte:^3}")
        elif readable_ascii and byte not in range(0, 32) and byte != 127:
            readable_chars.append(f"{chr(byte):>2}")
            readable_chars_compact.append(chr(byte))
            hex_chars.append(hex_byte)
        else:
            readable_chars.append(f"<{byte:02X}>")
            readable_chars_compact.append(f"<{byte:02X}>")
            hex_chars.append(f"{hex_byte:^4}")
    return "".join(readable_chars_compact) + "\n" + " ".join(readable_chars) + "\n" + " ".join(hex_chars)