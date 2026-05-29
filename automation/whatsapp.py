import os
import re
import time
import urllib.parse
from memory.db import Memory

def _load_default_country_code() -> str:
    """Default dial prefix when a contact number has no + country code."""
    code = os.environ.get('DEFAULT_COUNTRY_CODE', '+1').strip()
    if not code.startswith('+'):
        code = '+' + code.lstrip('+')
    return code

class WhatsApp:
    def __init__(self, memory: Memory):
        self.memory = memory
        self.driver = None  # Selenium WebDriver instance
        self.default_country_code = _load_default_country_code()

    def _clean_number(self, number: str) -> str:
        """Strip spaces, dashes — keep digits and leading +"""
        num = re.sub(r'[^0-9+]', '', number)
        if not num.startswith('+'):
            num = self.default_country_code + num.lstrip('0')
        return num

    def _get_driver(self):
        """Get or create Selenium WebDriver for WhatsApp Web."""
        if self.driver:
            return self.driver
        
        try:
            from selenium import webdriver
            from selenium.webdriver.chrome.service import Service
            from selenium.webdriver.chrome.options import Options
            from webdriver_manager.chrome import ChromeDriverManager
            
            # Setup Chrome options
            chrome_options = Options()
            chrome_options.add_argument('--start-maximized')
            chrome_options.add_argument('--disable-blink-features=AutomationControlled')
            chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
            chrome_options.add_experimental_option('useAutomationExtension', False)
            
            # Create driver
            service = Service(ChromeDriverManager().install())
            self.driver = webdriver.Chrome(service=service, options=chrome_options)
            
            return self.driver
        except Exception as e:
            print(f"[ADVENT] Could not initialize Selenium: {e}")
            return None

    def send(self, contact_name: str, message: str) -> str:
        # Look up contact
        number = self.memory.get_contact(contact_name.lower())
        if not number:
            return (f"I don't have {contact_name}'s number saved. "
                    f"Say: Hey ADVENT, save {contact_name} number then tell me the number.")

        number  = self._clean_number(number)
        message = message.strip()
        encoded = urllib.parse.quote(message)

        # Try WhatsApp Desktop URI scheme first
        uri = f"whatsapp://send/?phone={number}&text={encoded}"
        try:
            os.startfile(uri)
            time.sleep(3.5)
            # Auto-press Enter to send
            import pyautogui
            pyautogui.hotkey('enter')
            return f"Message sent to {contact_name}."
        except Exception:
            pass

        # Fallback — WhatsApp Web
        url = f"https://wa.me/{number}?text={encoded}"
        os.startfile(url)
        time.sleep(4.5)
        import pyautogui
        pyautogui.hotkey('enter')
        return f"Opened WhatsApp Web for {contact_name}. Message pre-filled."

    def save_contact(self, name: str, number: str) -> str:
        clean = self._clean_number(number)
        self.memory.save_contact(name.lower(), clean)
        return f"Saved. {name} is now {clean} in my contacts."

    def list_contacts(self) -> str:
        contacts = self.memory.all_contacts()
        if not contacts:
            return "No contacts saved yet."
        names = ", ".join(contacts.keys())
        return f"I know: {names}."

    def _parse_save_command(self, command: str) -> tuple:
        """
        Parse: "save deepika number 9876543210"
               "add contact rahul 9123456789"
               "9876543210" (just a number when in save context)
        Returns (name, number) or (None, None)
        """
        command = command.lower().strip()
        
        # If it's just a number (user responding to "what's the number?")
        if re.match(r'^[\d\s\+\-]+$', command):
            return None, command
        
        for prefix in ["save contact", "add contact", "save", "remember contact",
                       "store contact", "add", "remember"]:
            if command.startswith(prefix):
                rest = command[len(prefix):].strip()
                # Split into name and number
                parts = rest.split()
                # Find where digits start
                for i, p in enumerate(parts):
                    if re.search(r'\d', p):
                        name   = " ".join(parts[:i]).replace("number", "").strip()
                        number = " ".join(parts[i:])
                        if name and number:
                            return name, number
                # If no number found, maybe it's just the name
                if rest and not any(c.isdigit() for c in rest):
                    return rest.replace("number", "").strip(), None
        return None, None
    
    def send_with_search(self, contact_name: str, message: str, search_in_app: bool = True) -> str:
        """
        Opens WhatsApp Web using Selenium and sends message reliably.
        """
        # Look up contact
        number = self.memory.get_contact(contact_name.lower())
        if not number:
            return (f"I don't have {contact_name}'s number saved. "
                    f"Say: save {contact_name} number, then tell me the number.")

        number = self._clean_number(number)
        message = message.strip()
        
        try:
            from selenium.webdriver.common.by import By
            from selenium.webdriver.support.ui import WebDriverWait
            from selenium.webdriver.support import expected_conditions as EC
            from selenium.common.exceptions import TimeoutException
            
            # Get or create driver
            driver = self._get_driver()
            if not driver:
                # Fallback to old method if Selenium fails
                return self._send_fallback(contact_name, number, message)
            
            # Navigate to WhatsApp Web with pre-filled message
            encoded = urllib.parse.quote(message)
            url = f"https://web.whatsapp.com/send?phone={number}&text={encoded}"
            driver.get(url)
            
            # Wait for WhatsApp to load (either QR code or chat)
            time.sleep(5.0)
            
            # Check if we need to scan QR code
            try:
                qr_code = driver.find_element(By.CSS_SELECTOR, "canvas[aria-label='Scan me!']")
                if qr_code:
                    return "Please scan the QR code in the browser to log into WhatsApp Web first."
            except:
                pass  # QR code not found, we're logged in
            
            # Wait for message input box to be available
            try:
                # Wait for the message input box
                message_box = WebDriverWait(driver, 15).until(
                    EC.presence_of_element_located((By.CSS_SELECTOR, "div[contenteditable='true'][data-tab='10']"))
                )
                
                # Clear and type message
                message_box.clear()
                message_box.send_keys(message)
                time.sleep(0.5)
                
                # Find and click send button
                send_button = driver.find_element(By.CSS_SELECTOR, "button[aria-label='Send']")
                send_button.click()
                
                time.sleep(1.0)
                return f"Sent '{message}' to {contact_name}."
                
            except TimeoutException:
                return f"Could not find message box. Make sure WhatsApp Web is loaded properly."
                
        except Exception as e:
            print(f"[ADVENT] Selenium error: {e}")
            # Fallback to old method
            return self._send_fallback(contact_name, number, message)
    
    def _send_fallback(self, contact_name: str, number: str, message: str) -> str:
        """Fallback method using pyautogui when Selenium is not available."""
        import pyautogui
        import subprocess
        
        encoded = urllib.parse.quote(message)
        url = f"https://web.whatsapp.com/send?phone={number}&text={encoded}"
        
        # Open in browser
        subprocess.Popen(['cmd', '/c', 'start', url], shell=True)
        time.sleep(8.0)
        
        # Try to focus WhatsApp window
        import ctypes
        
        def find_whatsapp_window():
            def enum_callback(hwnd, results):
                if ctypes.windll.user32.IsWindowVisible(hwnd):
                    length = ctypes.windll.user32.GetWindowTextLengthW(hwnd)
                    if length > 0:
                        buf = ctypes.create_unicode_buffer(length + 1)
                        ctypes.windll.user32.GetWindowTextW(hwnd, buf, length + 1)
                        title = buf.value.lower()
                        if 'whatsapp' in title:
                            results.append(hwnd)
                return True
            
            results = []
            WNDENUMPROC = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_int, ctypes.c_int)
            ctypes.windll.user32.EnumWindows(WNDENUMPROC(enum_callback), 0)
            return results[0] if results else None
        
        whatsapp_hwnd = find_whatsapp_window()
        if whatsapp_hwnd:
            ctypes.windll.user32.SetForegroundWindow(whatsapp_hwnd)
            time.sleep(1.0)
        
        # Click message box and send
        screen_width, screen_height = pyautogui.size()
        pyautogui.click(screen_width // 2, int(screen_height * 0.9))
        time.sleep(1.0)
        
        pyautogui.hotkey('ctrl', 'a')
        time.sleep(0.2)
        pyautogui.write(message, interval=0.02)
        time.sleep(0.5)
        pyautogui.press('enter')
        
        return f"Sent '{message}' to {contact_name}."
    
    def close_driver(self):
        """Close Selenium driver when done."""
        if self.driver:
            try:
                self.driver.quit()
            except:
                pass
            self.driver = None