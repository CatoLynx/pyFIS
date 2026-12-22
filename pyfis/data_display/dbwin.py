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

from ..utils.serial import ensure_serial_port
from ..utils.printing import debug_message_verbose


class DbWinDisplay:
    CMD_TEXT_DISABLE_ALL_PAGES = 0x01
    CMD_TEXT = 0x02
    CMD_END_COMMAND = 0x03
    CMD_TIMED_TEXT = 0x04
    CMD_SET_TIME = 0x05
    CMD_SET_DATE = 0x06
    CMD_SET_DIM_TIME = 0x07
    CMD_CHECKSUM = 0x08
    CMD_END_COMM = 0x09
    CMD_CLEAR_MEMORY = 0x10
    
    EFF_JUMP = 0x31
    EFF_VERTICAL = 0x32
    EFF_OPEN = 0x33
    EFF_FLASH = 0x34
    EFF_RANDOM = 0x35
    EFF_TIME_DATE = 0x36
    EFF_SPARKLE = 0x37
    EFF_FREEZE = 0x38
    
    FONT_NORMAL = 0x31
    FONT_BOLD = 0x32
    FONT_SCRIPT = 0x33
    
    def __init__(self, port, address, baudrate = 9600, bytesize = 8, parity = 'N',
                 stopbits = 1, timeout = 2.0, exclusive = True, debug = False,
                 ignore_checksum = False, encoding_errors = "replace", encoding = "cp437"):
        """
        port:
        The serial port to use for communication
        
        address:
        Address of the display (starting at 1, or 0 for broadcast)
        
        ignore_checksum:
        If True, send 0xAA 0xAA as the checksum which tells the display to not check the checksum
        """
        
        self.device = ensure_serial_port(port,
            baudrate = baudrate,
            bytesize = bytesize,
            parity = parity,
            stopbits = stopbits,
            timeout = timeout,
            exclusive = exclusive)
        self.debug = debug
        self.address = address
        self.ignore_checksum = ignore_checksum
        self.encoding_errors = encoding_errors
        self.encoding = encoding
        self.command_collection_active = False
        self.current_payload = bytearray()
    
    def debug_message(self, message, receive = False):
        """
        Print a message to standard output if the debug flag is set.
        
        message:
        The message to print
        
        receive:
        Whether to print the message as sent or received
        """
        
        if self.debug:
            action = "Received" if receive else "Sending"
            message_debug = debug_message_verbose(message, readable_ascii=True, readable_ctrl=False)
            print("{} message:".format(action))
            print(message_debug + "\n")
    
    def begin_message(self):
        self.command_collection_active = True
        self.current_payload = bytearray()

    def finish_message(self):
        self.command_collection_active = False
        return self.send_message(self.current_payload)
    
    def read_response(self):
        # Returns True on ACK, False on NACK, and None on malformed answer
        data = self.device.read(5) # Spec says 4 but my display keeps sending 5...
        self.debug_message(data, receive=True)
        if len(data) < 4:
            return None
        return (data[2] == 0x06)
    
    def send_message(self, message):
        if self.command_collection_active:
            self.current_payload += message
            return
        
        # Header with address
        raw_message = bytearray([0x0F, 0x20 + self.address, 0x0E])
        
        # Command(s)
        raw_message += message
        
        # Checksum
        raw_message.append(self.CMD_CHECKSUM)
        if self.ignore_checksum:
            raw_message += bytearray([0xAA, 0xAA])
        else:
            checksum = sum(raw_message)
            checksum_lsb = (checksum & 0xFF) | 0x80
            checksum_msb = ((checksum >> 8) & 0xFF) | 0x80
            raw_message += bytearray([checksum_msb, checksum_lsb])
        
        # End of message
        raw_message.append(self.CMD_END_COMM)
        self.debug_message(raw_message)
        self.device.write(raw_message)
        
        # Read response
        return self.read_response()
    
    def clear_memory(self):
        """
        Clear memory contents. This command can not be mixed in with others!
        """
        
        raw_message = bytearray([0x0F, 0x20 + self.address, 0x0E, self.CMD_CLEAR_MEMORY, self.CMD_END_COMM])
        self.debug_message(raw_message)
        self.device.write(raw_message)
    
    def text(self, page, effect, font, display_time, text, disable_all_pages = False):
        """
        Set text on a page.
        This will clear any schedule this page might have had.
        
        page: Page number for this text
        effect: Animation effect when showing this page
        font: Font for this page
        display_time: How long to display this page in seconds (1 to 19, or 0 to disable page)
        text: The text to display
        disable_all_pages: If True, all other pages except this one will be disabled
        """
        
        message = bytearray([
            self.CMD_TEXT_DISABLE_ALL_PAGES if disable_all_pages else self.CMD_TEXT,
            0x5C,
            0x30 + page // 10,
            0x30 + page % 10,
            effect,
            font,
            0x30 + display_time,
            0x3A
        ])
        message += text.encode(self.encoding, errors=self.encoding_errors)
        message.append(self.CMD_END_COMMAND)
        return self.send_message(message)
    
    def schedule_page(self, page, start_dt_1 = None, end_dt_1 = None, start_weekday_1 = None, end_weekday_1 = None, start_dt_2 = None, end_dt_2 = None, start_weekday_2 = None, end_weekday_2 = None, start_dt_3 = None, end_dt_3 = None, start_weekday_3 = None, end_weekday_3 = None):
        """
        Schedule a page with up to three time slots for it to be shown.
        
        page: Page number to be scheduled
        start_dt_1...3: Start date and times to show the page
        end_dt_1...3: End date and times to show the page
        start_weekday_1: Start weekday to show the page (1 to 7 for Monday to Sunday)
        end_weekday_1: End weekday to show the page (1 to 7 for Monday to Sunday)
        """
        
        message = bytearray([
            self.CMD_TIMED_TEXT,
            0x5C,
            0x30 + page // 10,
            0x30 + page % 10
        ])
        
        slots = [
            (start_dt_1, end_dt_1, start_weekday_1, end_weekday_1),
            (start_dt_2, end_dt_2, start_weekday_2, end_weekday_2),
            (start_dt_3, end_dt_3, start_weekday_2, end_weekday_3)
        ]
        for (start_dt, end_dt, start_weekday, end_weekday) in slots:
            if start_dt is not None and end_dt is not None:
                message += bytearray([
                    0x30 + start_dt.month // 10,
                    0x30 + start_dt.month % 10,
                    0x30 + start_dt.day // 10,
                    0x30 + start_dt.day % 10,
                    0x30 + start_dt.hour // 10,
                    0x30 + start_dt.hour % 10,
                    0x30 + start_dt.minute // 10,
                    0x30 + start_dt.minute % 10,
                    0x30 + end_dt.month // 10,
                    0x30 + end_dt.month % 10,
                    0x30 + end_dt.day // 10,
                    0x30 + end_dt.day % 10,
                    0x30 + end_dt.hour // 10,
                    0x30 + end_dt.hour % 10,
                    0x30 + end_dt.minute // 10,
                    0x30 + end_dt.minute % 10,
                    0x30 + (start_weekday or 1),
                    0x30 + (end_weekday or 7),
                ])
            else:
                message += bytearray([0x2A] * 18) # Asterisks mean "always valid"
        message.append(self.CMD_END_COMMAND)
        return self.send_message(message)
    
    def set_time(self, time_obj):
        """
        Set device time.
        
        time_obj: A datetime.time object
        """
        
        message = bytearray([
            self.CMD_SET_TIME,
            0x30 + time_obj.hour // 10,
            0x30 + time_obj.hour % 10,
            0x30 + time_obj.minute // 10,
            0x30 + time_obj.minute % 10,
            0x30 + time_obj.second // 10,
            0x30 + time_obj.second % 10,
            self.CMD_END_COMMAND
        ])
        return self.send_message(message)
    
    def set_date(self, date_obj):
        """
        Set device date.
        
        date_obj: A datetime.date object
        """
        
        message = bytearray([
            self.CMD_SET_DATE,
            0x30 + (date_obj.year % 100) // 10,
            0x30 + (date_obj.year % 100) % 10,
            0x30 + date_obj.month // 10,
            0x30 + date_obj.month % 10,
            0x30 + date_obj.day // 10,
            0x30 + date_obj.day % 10,
            0x30 + date_obj.weekday() + 1,
            self.CMD_END_COMMAND
        ])
        return self.send_message(message)

    def set_datetime(self, dt):
        """
        Set both device time and date.
        
        dt: A datetime object
        """

        status = self.set_time(dt.time())
        if not status:
            return status
        return self.set_date(dt.date())
    
    def set_dim_time(self, start_time, end_time):
        """
        Set display dimming start and end times.
        
        start_time: A datetime.time object
        end_time:   A datetime.time object
        """
        
        message = bytearray([
            self.CMD_SET_DIM_TIME,
            0x30 + start_time.hour // 10,
            0x30 + start_time.hour % 10,
            0x30 + start_time.minute // 10,
            0x30 + start_time.minute % 10,
            0x30 + end_time.hour // 10,
            0x30 + end_time.hour % 10,
            0x30 + end_time.minute // 10,
            0x30 + end_time.minute % 10,
            self.CMD_END_COMMAND
        ])
        return self.send_message(message)
