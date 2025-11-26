import re
import json
import requests
from requests.exceptions import ConnectTimeout, ReadTimeout, Timeout, RequestException
from requests.auth import HTTPDigestAuth, HTTPBasicAuth

import time

from urllib.parse import urlparse

from fpylib.a_logger.a_logger import CLogger


class AHttpRequest():
    """
    ARequest Klasse für HTTP Requests mit Timeout und Logging
    """
    
    GET = "GET"
    POST = "POST"
    PUT = "PUT"
    DELETE = "DELETE"
    
    AUTH_DIGEST = "DIGEST"
    AUTH_BASIC = "BASIC"
    AUTH_NONE = "NONE"
    AUTH_UNKNOWN = "UNKNOWN"
    AUTH_AUTO = "AUTO"
    
    def __init__(self, 
                 url: str, 
                 usr: str = None, pwd: str = None, 
                 timeout: int = 5,
                 auth_method: str = AUTH_UNKNOWN,
                 logging_level: int = CLogger.LOG_LVL_INFO  ):
        self.url = url
        self.usr = usr 
        self.pwd = pwd
        self.auth_method = auth_method
        if self.auth_method == AHttpRequest.AUTH_UNKNOWN:
            self.auth_method = AHttpRequest.AUTH_AUTO
            if usr is None or pwd is None:
                self.auth_method = AHttpRequest.AUTH_NONE
            else:
                self.get_auth_method(self.url, 
                                     self.usr, 
                                     self.pwd, 
                                     timeout=timeout)
        if self.auth_method == AHttpRequest.AUTH_DIGEST:
            self.auth = HTTPDigestAuth(self.usr, self.pwd)
        elif self.auth_method == AHttpRequest.AUTH_BASIC:
            self.auth = HTTPBasicAuth(self.usr, self.pwd)
        else:
            self.auth = None
        self.timeout = timeout
        logger = CLogger()
        logger.set_logging_level(logging_level)
        pass
    
    def get(self, headers=None) -> tuple:
        return self.request_with_timeout(self.url, self.usr, self.pwd, AHttpRequest.GET, 
                                    timeout=self.timeout, headers=headers)

    def post(self, data=None, json_data=None, headers=None) -> tuple:
        return self.request_with_timeout(self.url, self.usr, self.pwd, AHttpRequest.POST, 
                                    timeout=self.timeout, data=data, json_data=json_data, headers=headers)
    
    def put(self, data=None, json_data=None, headers=None) -> tuple:
        return self.request_with_timeout(self.url, self.usr, self.pwd, AHttpRequest.PUT, 
                                    timeout=self.timeout, data=data, json_data=json_data, headers=headers)
    
    def delete(self, headers=None) -> tuple:
        return self.request_with_timeout(self.url, self.usr, self.pwd, AHttpRequest.DELETE, 
                                    timeout=self.timeout, headers=headers)
        
    def get_auth_method(self, url, 
                        user=None, pwd=None, 
                        headers=None, timeout=5):
        headers = headers or {}
        # 1) probe request without auth
        r = requests.get(url, 
                         allow_redirects=False, 
                         timeout=timeout, headers=headers)
        www = r.headers.get("WWW-Authenticate", "")
        if r.status_code == 401 and "Digest" in www and user and pwd:
            self.auth_method = AHttpRequest.AUTH_DIGEST
            r = requests.get(url, auth=HTTPDigestAuth(user, pwd), timeout=timeout, headers=headers)
            if r.status_code != 200:
                self.lodger.error(f"Digest auth failed: {r.status_code}")
        elif r.status_code == 401 and "Basic" in www and user and pwd:
            self.auth_method = AHttpRequest.AUTH_BASIC
            # preemptive Basic
            r = requests.get(url, auth=HTTPBasicAuth(user, pwd), timeout=timeout, headers=headers)
            if r.status_code != 200:
                self.logger.error(f"Basic auth failed: {r.status_code}")
        # Redirect to login page => form-based auth likely
        elif r.status_code in (301, 302) and "login" in (r.headers.get("Location") or "").lower():
            raise RuntimeError("Form-based login required (check site in browser).")
        
    def request_with_timeout(self, 
                             request_url, 
                             usr, pwd, 
                             method, timeout=5, 
                             data=None, json_data=None, 
                             headers=None) -> tuple:
        """
        Executes an HTTP request with timeout – supports -d parameter like curl
        
        Args:
            request_url (str): URL for the request
            usr (str): Username for authentication
            pwd (str): Password for authentication  
            method (str): HTTP method ("GET", "POST", "PUT", "DELETE")
            timeout (int): Timeout in seconds
            data (str|dict): Raw data for POST/PUT (equivalent to curl -d 'data')
            json_data (dict): JSON data for POST/PUT (equivalent to curl -d '{"key":"value"}')
            headers (dict): Additional headers
            
        Returns:
            tuple: (response, success_flag)
        """
        logger = CLogger()
        ip = self.extract_ip_regex(request_url)  # IP für bessere Logs extrahieren
        
        # Default headers setzen
        if headers is None:
            headers = {}
        
        # Content-Type für JSON setzen wenn json_data verwendet wird
        if json_data is not None:
            headers['Content-Type'] = 'application/json'
        
        try:
            if method == self.GET:
                if usr is None and pwd is None:
                    response = requests.get(request_url, timeout=timeout, headers=headers)
                else:
                    response = requests.get(request_url, auth=self.auth, timeout=timeout, headers=headers)
            elif method == self.POST:
                # Verschiedene Datenformate unterstützen
                if json_data is not None:
                    # JSON-Daten senden (entspricht curl -d '{"key":"value"}' -H "Content-Type: application/json")
                    response = requests.post(request_url, auth=(usr, pwd), timeout=timeout, 
                                        json=json_data, headers=headers)
                elif data is not None:
                    # Raw Daten senden (entspricht curl -d 'raw_data')
                    response = requests.post(request_url, auth=(usr, pwd), timeout=timeout, 
                                        data=data, headers=headers)
                else:
                    # POST ohne Daten
                    response = requests.post(request_url, auth=(usr, pwd), timeout=timeout, headers=headers)
            elif method == self.PUT:
                if json_data is not None:
                    response = requests.put(request_url, auth=(usr, pwd), timeout=timeout, 
                                        json=json_data, headers=headers)
                elif data is not None:
                    response = requests.put(request_url, auth=(usr, pwd), timeout=timeout, 
                                        data=data, headers=headers)
                else:
                    response = requests.put(request_url, auth=(usr, pwd), timeout=timeout, headers=headers)
            elif method == self.DELETE:
                response = requests.delete(request_url, auth=(usr, pwd), timeout=timeout, headers=headers)
            else:
                logger.error(f"Unsupported method: {method}")
                return {"error": f"Unsupported method: {method}"}, False
            
            self.__log(response)
            #logger.debug(f"Recordings response: {response.status_code} {response.text}")
            # if response is 200, then return json
            if response.status_code == 200:
                return response, True
            return {"error": f"Failed to retrieve recordings {response.status_code}"}, False
        except ConnectTimeout:
            logger.error(f"Connection timeout to {ip}")
            return {"error": "Connection timeout"}, False
        except ReadTimeout:
            logger.error(f"Read timeout from {ip}")
            return {"error": "Read timeout"}, False
        except Timeout:
            logger.error(f"General timeout with {ip}")
            return {"error": "Timeout"}, False
        except RequestException as e:
            logger.error(f"Request error to {ip}: {e}")
            return {"error": f"Request failed: {e}"}, False

    def __log(self, response: requests.Response):
        logger = CLogger()
        try:
            # Raw HTTP Request wie er über das Netzwerk geht
            request = response.request
            # Einfache URL mit eingebettetem Auth (wie gewünscht)
            auth_url = self.build_auth_url(request)
            logger.debug(f"DIRECT URL: {auth_url}")
            logger.debug(f"RESPONSE: {response.status_code} - {response.text}")
            
        except Exception as e:
            logger.error(f"Error logging request/response: {e}")

    def build_auth_url(self,request):
        """Return URL with embedded Username/Password """
        import base64
        from urllib.parse import urlparse
        
        # Auth-Header dekodieren
        auth_header = request.headers.get('Authorization', '')
        username = password = ""
        
        if auth_header.startswith('Basic '):
            try:
                encoded = auth_header.replace('Basic ', '')
                decoded = base64.b64decode(encoded).decode('utf-8')
                username, password = decoded.split(':', 1)
            except:
                pass
        
        # URL parsen
        parsed = urlparse(request.url)
        
        # URL mit Auth zusammenbauen
        if username and password:
            auth_url = f"{parsed.scheme}://{username}:{password}@{parsed.netloc}{parsed.path}"
            if parsed.query:
                auth_url += f"?{parsed.query}"
            return auth_url
        else:
            return request.url
        
    def extract_ip_regex(self, url):
        """
        Alternative Methode: IP-Extraktion mit Regex (nur IPv4)
        
        Args:
            url (str): URL mit IP-Adresse
            
        Returns:
            str: IP-Adresse oder None
        """
        # Regex für IPv4-Adressen
        ipv4_pattern = r'\b(?:[0-9]{1,3}\.){3}[0-9]{1,3}\b'
        match = re.search(ipv4_pattern, url)
        
        if match:
            return match.group(0)
        return None

# def try_request():
#     url = "http://192.168.188.54/hy-cgi/ptz.cgi?cmd=ptzctrl&act=left"  # ohne user:pass@
#     user = "admin"
#     pwd = "123456"

#     # 1) Erst kurz Header prüfen, um Auth‑Schema zu sehen
#     r = requests.get(url, allow_redirects=False, timeout=5)
#     print("status", r.status_code, "WWW-Authenticate:", r.headers.get("WWW-Authenticate"))

#     # 2) Falls WWW-Authenticate enthält "Digest" -> DigestAuth
#     r = requests.get(url, auth=HTTPDigestAuth(user, pwd), timeout=5)
#     print("digest:", r.status_code)

#     # 3) Falls Basic oder Browser-works -> Basic Auth (preemptive)
#     r = requests.get(url, auth=HTTPBasicAuth(user, pwd), timeout=5)
#     print("basic:", r.status_code)

#     # 4) Manche Kameras brauchen UA oder andere Header
#     headers = {"User-Agent": "Mozilla/5.0"}
#     r = requests.get(url, auth=HTTPBasicAuth(user, pwd), headers=headers, timeout=5)
#     print("basic+ua:", r.status_code)
# # ...existing code...

if __name__ == "__main__":
    #try_request()
    #exit(0)
    
    # Einfacher Test der AHttpRequest Klasse
    test_url = "http://192.168.188.54/hy-cgi/ptz.cgi?cmd=ptzctrl&act=left"
    test_usr = "admin"
    test_pwd = "123456"
    
    http_request = AHttpRequest(test_url, test_usr, test_pwd, timeout=5, 
                                logging_level=CLogger.LOG_LVL_DEBUG)
    response, success = http_request.get()
    
    if success:
        print("Request erfolgreich:", response)
    else:
        print("Request fehlgeschlagen:", response)