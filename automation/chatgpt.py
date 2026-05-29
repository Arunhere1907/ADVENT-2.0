"""
ChatGPT Integration Module for ADVENT
Opens ChatGPT, sends prompt, waits for response, and copies it.
"""

import time
import pyautogui
import pyperclip
import webbrowser

class ChatGPTHelper:
    def __init__(self):
        self.chatgpt_url = "https://chat.openai.com"
        self.last_response = ""
        self.use_selenium = False
        
        # Try to import selenium
        try:
            from selenium import webdriver
            from selenium.webdriver.common.by import By
            from selenium.webdriver.support.ui import WebDriverWait
            from selenium.webdriver.support import expected_conditions as EC
            from selenium.webdriver.chrome.options import Options
            self.use_selenium = True
            print("[ADVENT] Selenium available for ChatGPT")
        except ImportError:
            print("[ADVENT] Selenium not available, using fallback method")
    
    def send_prompt(self, prompt: str) -> str:
        """
        Opens ChatGPT, sends prompt, waits for response, and copies it.
        Returns status message.
        """
        # Use pyautogui method (more reliable with existing browser session)
        return self._send_with_pyautogui(prompt)
    
    def _send_with_selenium(self, prompt: str) -> str:
        """Send prompt using Selenium for better reliability."""
        try:
            from selenium import webdriver
            from selenium.webdriver.common.by import By
            from selenium.webdriver.common.keys import Keys
            from selenium.webdriver.support.ui import WebDriverWait
            from selenium.webdriver.support import expected_conditions as EC
            from selenium.webdriver.chrome.options import Options
            from selenium.webdriver.chrome.service import Service
            
            # Setup Chrome options to use existing profile
            options = Options()
            options.add_argument('--start-maximized')
            
            # Use existing Chrome profile (where user is already logged in)
            import os
            user_data_dir = os.path.join(os.environ['LOCALAPPDATA'], 'Google', 'Chrome', 'User Data')
            if os.path.exists(user_data_dir):
                # Use a separate profile to avoid conflicts
                options.add_argument(f'--user-data-dir={user_data_dir}')
                options.add_argument('--profile-directory=Default')
            
            # Disable automation flags
            options.add_experimental_option("excludeSwitches", ["enable-automation"])
            options.add_experimental_option('useAutomationExtension', False)
            
            # Create driver
            driver = webdriver.Chrome(options=options)
            driver.get(self.chatgpt_url)
            
            # Wait longer for page to fully load
            time.sleep(5)
            
            # Find the textarea input with better waiting
            try:
                # ChatGPT uses a contenteditable div or textarea
                input_selectors = [
                    "textarea[placeholder*='Message']",
                    "textarea[placeholder*='message']",
                    "textarea#prompt-textarea",
                    "textarea",
                    "div[contenteditable='true']"
                ]
                
                input_element = None
                for selector in input_selectors:
                    try:
                        # Wait for element to be present AND visible
                        input_element = WebDriverWait(driver, 10).until(
                            EC.element_to_be_clickable((By.CSS_SELECTOR, selector))
                        )
                        print(f"[ADVENT] Found input with selector: {selector}")
                        break
                    except:
                        continue
                
                if not input_element:
                    driver.quit()
                    return "Couldn't find ChatGPT input field. Please try manual method."
                
                # Scroll to element and click
                driver.execute_script("arguments[0].scrollIntoView(true);", input_element)
                time.sleep(0.5)
                
                # Click to focus
                input_element.click()
                time.sleep(0.5)
                
                # Clear any existing text
                input_element.clear()
                time.sleep(0.3)
                
                # Type the prompt character by character (more reliable)
                for char in prompt:
                    input_element.send_keys(char)
                    time.sleep(0.02)
                
                time.sleep(0.5)
                
                # Send the message (try multiple methods)
                try:
                    input_element.send_keys(Keys.RETURN)
                except:
                    # Fallback: try to find and click send button
                    try:
                        send_button = driver.find_element(By.CSS_SELECTOR, "button[data-testid='send-button']")
                        send_button.click()
                    except:
                        # Last resort: press Enter via JavaScript
                        driver.execute_script("""
                            var event = new KeyboardEvent('keydown', {
                                key: 'Enter',
                                code: 'Enter',
                                keyCode: 13,
                                which: 13,
                                bubbles: true
                            });
                            arguments[0].dispatchEvent(event);
                        """, input_element)
                
                # Wait for response
                wait_time = self._estimate_wait_time(prompt)
                print(f"[ADVENT] Waiting {wait_time}s for response...")
                time.sleep(wait_time)
                
                # Try to find and copy the response
                # ChatGPT responses are usually in divs with specific classes
                response_selectors = [
                    "div[data-message-author-role='assistant']",
                    "div.markdown",
                    "div.group.w-full",
                    "div[class*='markdown']"
                ]
                
                response_text = ""
                for selector in response_selectors:
                    try:
                        elements = driver.find_elements(By.CSS_SELECTOR, selector)
                        if elements:
                            # Get the last response
                            response_text = elements[-1].text
                            if response_text and len(response_text) > 10:
                                print(f"[ADVENT] Found response with selector: {selector}")
                                break
                    except:
                        continue
                
                if response_text:
                    # Copy to clipboard
                    pyperclip.copy(response_text)
                    self.last_response = response_text
                    driver.quit()
                    return f"Sent to ChatGPT and copied response ({len(response_text)} chars). Paste with Ctrl+V."
                else:
                    # Fallback: try to get all text from the page
                    try:
                        body_text = driver.find_element(By.TAG_NAME, "body").text
                        # Try to extract just the response part
                        lines = body_text.split('\n')
                        # Look for the response after the prompt
                        response_lines = []
                        found_prompt = False
                        for line in lines:
                            if prompt.lower() in line.lower():
                                found_prompt = True
                                continue
                            if found_prompt and line.strip():
                                response_lines.append(line)
                        
                        if response_lines:
                            response_text = '\n'.join(response_lines[:50])  # Take first 50 lines
                            pyperclip.copy(response_text)
                            self.last_response = response_text
                            driver.quit()
                            return f"Copied response ({len(response_text)} chars). Paste with Ctrl+V."
                    except:
                        pass
                    
                    driver.quit()
                    return "Sent to ChatGPT but couldn't copy response. Please copy manually (Ctrl+A, Ctrl+C)."
                    
            except Exception as e:
                driver.quit()
                print(f"[ADVENT] Selenium error: {str(e)}")
                return f"Error with Selenium: {str(e)[:100]}. Try manual copy."
                
        except Exception as e:
            return f"Error: {str(e)}"
    
    def _send_with_pyautogui(self, prompt: str) -> str:
        """Fallback method using pyautogui - works with existing browser session."""
        try:
            # Open ChatGPT in default browser (will use existing session)
            webbrowser.open(self.chatgpt_url)
            time.sleep(4.0)  # Wait for page to load
            
            # Click on the text input area (bottom center of screen)
            screen_width, screen_height = pyautogui.size()
            input_x = screen_width // 2
            input_y = int(screen_height * 0.92)
            
            # Click to focus
            pyautogui.click(input_x, input_y)
            time.sleep(0.8)
            
            # Type the prompt slowly for reliability
            for char in prompt:
                pyautogui.write(char, interval=0.03)
            
            time.sleep(0.5)
            
            # Press Enter to send
            pyautogui.press('enter')
            
            # Wait for response
            wait_time = self._estimate_wait_time(prompt)
            print(f"[ADVENT] Waiting {wait_time}s for ChatGPT response...")
            time.sleep(wait_time)
            
            # Now try to copy the response
            # Method 1: Try to find and click the copy button on code blocks
            # ChatGPT has copy buttons that appear on hover
            
            # Method 2: Select the response area
            # Click in the middle of the screen where responses appear
            response_y = int(screen_height * 0.45)
            pyautogui.click(input_x, response_y)
            time.sleep(0.5)
            
            # Try to select the last response by using keyboard shortcuts
            # Press Ctrl+Home to go to top
            pyautogui.hotkey('ctrl', 'home')
            time.sleep(0.3)
            
            # Press Ctrl+End to go to bottom
            pyautogui.hotkey('ctrl', 'end')
            time.sleep(0.3)
            
            # Now select upward to get the response
            # Hold Shift and press Page Up a few times
            for _ in range(3):
                pyautogui.hotkey('shift', 'pageup')
                time.sleep(0.2)
            
            # Copy the selection
            pyautogui.hotkey('ctrl', 'c')
            time.sleep(0.8)
            
            # Get the copied text
            response = pyperclip.paste()
            
            if response and len(response) > 20:
                self.last_response = response
                return f"Sent to ChatGPT and copied response ({len(response)} chars). Paste with Ctrl+V."
            else:
                # Fallback: Select all and copy
                pyautogui.hotkey('ctrl', 'a')
                time.sleep(0.5)
                pyautogui.hotkey('ctrl', 'c')
                time.sleep(0.8)
                
                response = pyperclip.paste()
                self.last_response = response
                
                if response and len(response) > 20:
                    return f"Copied page content ({len(response)} chars). Paste with Ctrl+V to see response."
                else:
                    return "Sent to ChatGPT. Please copy the response manually (select text and Ctrl+C)."
            
        except Exception as e:
            return f"Error: {str(e)}"
    
    def _estimate_wait_time(self, prompt: str) -> int:
        """Estimate wait time based on prompt length and complexity."""
        base_time = 5  # Base wait time in seconds
        
        # Add time based on prompt length
        word_count = len(prompt.split())
        if word_count > 50:
            base_time += 5
        if word_count > 100:
            base_time += 5
        
        # Add time for code-related prompts
        code_keywords = ['code', 'function', 'class', 'implement', 'write', 'create']
        if any(keyword in prompt.lower() for keyword in code_keywords):
            base_time += 5
        
        return base_time
    
    def get_last_response(self) -> str:
        """Get the last copied response."""
        return self.last_response if self.last_response else "No response yet"
    
    def open_chatgpt(self) -> str:
        """Just open ChatGPT without sending anything."""
        webbrowser.open(self.chatgpt_url)
        return "Opened ChatGPT"
