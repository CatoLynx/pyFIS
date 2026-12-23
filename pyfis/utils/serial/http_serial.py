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

import base64
import requests
import time
from requests.auth import HTTPBasicAuth
from .base_serial import BaseSerialPort


class HttpSerialPort(BaseSerialPort):
    """
    HTTP2Serial implementation
    
    Server must expose a /tx endpoint that takes Base64 encoded transmit data via POST
    and a /rx endpoint the provides Base64 encoded received data via GET
    """
    
    def __init__(self, base_url, read_timeout = 1.0, auth_user = None, auth_pw = None):
        """
        base_url: The base URL exposing /tx and /rx endpoints, without trailing slash
        read_timeout: Read timeout in seconds (float)
        auth_user: Optional HTTP Basic auth username
        auth_pw: Optional HTTP Basic auth password
        """
        self.base_url = base_url
        self.read_timeout = read_timeout
        if auth_user and auth_pw:
            self.auth = HTTPBasicAuth(auth_user, auth_pw)
        else:
            self.auth = None
    
    def open(self):
        pass
    
    def close(self):
        pass

    def write(self, data):
        payload = base64.b64encode(data)
        resp = requests.post(self.base_url + "/tx", data=payload, auth=self.auth)
        if resp.status_code != 200:
            return None
        return len(data)

    def read(self, length):
        resp = requests.get(self.base_url + "/rx", params={'len': length, 'timeout': int(self.read_timeout * 1000)}, auth=self.auth)
        if resp.status_code != 200:
            return None
        data = base64.b64decode(resp.text)
        return data

    def inWaiting(self):
        raise NotImplementedError

    def setRTS(self, state):
        pass

    def setDTR(self, state):
        pass

    def getCTS(self):
        return 0

    def getDSR(self):
        return 0

    def getRI(self):
        return 0

    def getCD(self):
        return 0
