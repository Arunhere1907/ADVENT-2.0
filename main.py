import os, sys, time, queue, threading, subprocess, re, shutil

try:
    from dotenv import load_dotenv
    load_dotenv(os.path.join(os.path.dirname(__file__), '.env'))
except ImportError:
    pass

from voice.listener       import Listener
from voice.speaker        import Speaker
from brain.classifier     import Classifier
from brain.style          import StyleModel
from brain.parser         import CommandParser
from automation.system    import SystemController
from automation.tracker   import AppTracker
from automation.focus     import FocusMonitor
from automation.notifier  import NotificationWatcher
from automation.organiser import FileOrganiser
from automation.whatsapp  import WhatsApp
from automation.recorder  import ScreenRecorder
from automation.timers    import TimerManager
from automation.clipboard import ClipboardManager
from automation.scheduler import MessageScheduler
from automation.reply_checker import ReplyChecker
from automation.file_finder import FileFinder
from automation.usage_reporter import UsageReporter
from automation.motivational import MotivationalQuotes
from automation.time_awareness import TimeAwareness
from automation.chatgpt   import ChatGPTHelper
from automation.gemini    import GeminiHelper
from automation.conversation import ConversationManager, SmartWriter, VisionAssistant
from automation.leetcode  import LeetCodeHelper
from memory.db            import Memory
from memory.context       import ConversationContext, EntityMemory
from bridge.server        import BridgeServer
from utils.startup        import register, unregister, is_registered

DOWNLOADS = os.path.join(os.path.expanduser("~"), "Downloads")

DESKTOP   = os.path.join(os.path.expanduser("~"), "Desktop")

def launch_widget():
    """Start the Electron floating widget. Requires Node.js and npm install in widget/."""
    widget_dir = os.path.join(os.path.dirname(__file__), 'widget')
    node_modules = os.path.join(widget_dir, 'node_modules')
    log_path = os.path.join(widget_dir, 'advent_widget.log')

    if not os.path.isdir(node_modules):
        print("[ADVENT] Widget not started: missing widget/node_modules")
        print("[ADVENT] Install widget dependencies:")
        print("         cd widget")
        print("         npm install")
        print("         cd ..")
        print("[ADVENT] Or run:  .\\setup.ps1")
        return

    if not shutil.which('npm'):
        print("[ADVENT] Widget not started: Node.js/npm not found on PATH.")
        print("[ADVENT] Install Node.js 18+ from https://nodejs.org/ then run setup.")
        return

    try:
        log = open(log_path, 'a', encoding='utf-8')
        proc = subprocess.Popen(
            ['npm', 'exec', '--', 'electron', '.'],
            cwd=widget_dir,
            stdout=log,
            stderr=subprocess.STDOUT,
        )
        print(f"[ADVENT] Widget launched (pid {proc.pid}). Log: widget/advent_widget.log")
    except Exception as e:
        print(f"[ADVENT] Widget failed to start: {e}")
        print("[ADVENT] See widget/advent_widget.log for details.")

HELP = (
    "I can open apps, type text, send WhatsApp messages, "
    "take screenshots, organise files, track focus, watch notifications, "
    "and learn from corrections. Say 'that was wrong' anytime to teach me. "
    "You can also type commands in the chat panel."
)

FUNCTIONS_SUMMARY = (
    "I can: Send WhatsApp messages (now or scheduled), Check if contacts replied, "
    "Play music on YouTube or Spotify, Open and close any app, Type text anywhere, "
    "Take screenshots, Record your screen, Set timers and alarms, Control volume and brightness, "
    "Shutdown/restart/sleep your PC, Paste from clipboard history, Search files across your PC, "
    "Generate daily and weekly usage reports, Provide motivational quotes, Enable focus mode, "
    "Change widget skins, Organize your files, Learn new commands from you, Remember contacts and context, "
    "Handle multi-step commands, Query ChatGPT for code and answers, and adapt to time of day!"
)

def correction_flow(last_command, last_intent, speaker, listener, clf, bridge, source='voice'):
    if not last_command:
        msg = "I don't remember my last command."
        speaker.say(msg)
        bridge.send_response(msg)
        return

    msg = (f"I thought '{last_command}' meant {last_intent.replace('_',' ')}. "
           f"What should I have done?")
    speaker.say(msg)
    bridge.send_response(msg)

    response = _get_input(listener, bridge, source, timeout=30)

    if not response:
        return
    intents = clf.all_intents()
    matched = next((i for i in intents
                    if i.replace('_',' ') in response or i in response), None)
    if not matched:
        matched = clf.predict(response)
    if matched and matched != "unknown":
        clf.add_example(last_command, matched)
        msg = f"Got it. Retrained. '{last_command}' now means {matched.replace('_',' ')}."
        speaker.say(msg)
        bridge.send_response(msg)
    else:
        msg = "Couldn't map that. Try saying the action more clearly."
        speaker.say(msg)
        bridge.send_response(msg)

def teach_flow(speaker, listener, clf, bridge, source='voice'):
    msg = "Say the phrase you want me to learn."
    speaker.say(msg)
    bridge.send_response(msg)

    phrase = _get_input(listener, bridge, source, timeout=30)

    if not phrase:
        return

    msg = f"What should '{phrase}' do?"
    speaker.say(msg)
    bridge.send_response(msg)

    action = _get_input(listener, bridge, source, timeout=30)

    if not action:
        return
    intents = clf.all_intents()
    matched = next((i for i in intents
                    if i.replace('_',' ') in action or i in action), None)
    if not matched:
        matched = clf.predict(action)
    if matched and matched != "unknown":
        clf.add_example(phrase, matched)
        msg = f"Learned. '{phrase}' -> {matched.replace('_',' ')}."
        speaker.say(msg)
        bridge.send_response(msg)
    else:
        msg = "Couldn't map that to a known action."
        speaker.say(msg)
        bridge.send_response(msg)

def _get_input(listener, bridge, source, timeout=30):
    if source == 'chat':
        start = time.time()
        while time.time() - start < timeout:
            msg = bridge.get_chat(timeout=0.5)
            if msg: return msg
        return None
    else:
        listener.trigger()
        start = time.time()
        while time.time() - start < timeout:
            msg = bridge.get_chat(timeout=0.2)
            if msg: 
                listener._triggered.clear()
                return msg
            if listener._triggered.is_set():
                text = listener._listen_and_transcribe(timeout=2)
                if text:
                    listener._triggered.clear()
                    return text
        listener._triggered.clear()
        return None

def handle_flow(context, command, speaker, listener, bridge, whatsapp, 
                entity_memory, source='voice', leetcode=None):
    """Handle ongoing conversation flows."""
    flow_type = context.active_flow
    
    if flow_type == 'save_contact':
        name = context.get_flow_data('name')
        number = context.get_flow_data('number')
        for_message = context.get_flow_data('for_message')
        
        # Parse the response
        parsed_name, parsed_number = whatsapp._parse_save_command(command)
        
        # Update what we have
        if parsed_number:
            number = parsed_number
        if parsed_name:
            name = parsed_name
        elif not name and not re.match(r'^[\d\s\+\-]+$', command):
            # If it's not a number and we don't have a name, treat it as name
            name = command.strip()
        
        # Check if we have everything
        if name and number:
            response = whatsapp.save_contact(name, number)
            speaker.say(response)
            bridge.send_response(response)
            
            # If this was for sending a message, send it now
            if for_message:
                time.sleep(1.0)
                msg_response = whatsapp.send(name, for_message)
                speaker.say(msg_response)
                bridge.send_response(msg_response)
            
            context.clear_flow()
            bridge.send_state('idle')
            return "continue"
        
        # Check for confirmation if we're waiting
        if context.get_flow_data('waiting_confirmation'):
            if any(word in command.lower() for word in ['yes', 'yeah', 'yep', 'sure', 'okay', 'ok', 'haan', 'send']):
                contact = context.get_flow_data('name')
                message = context.get_flow_data('for_message')
                response = whatsapp.send(contact, message)
                speaker.say(response)
                bridge.send_response(response)
                context.clear_flow()
                bridge.send_state('idle')
                return "continue"
            else:
                speaker.say("Okay, cancelled.")
                bridge.send_response("Okay, cancelled.")
                context.clear_flow()
                bridge.send_state('idle')
                return "continue"
        
        # Still missing something
        if not name:
            context.update_flow('number', number)
            msg = "What's the name for this contact?"
            speaker.say(msg)
            bridge.send_response(msg)
            bridge.send_state('idle')
            return "flow_continue"
        elif not number:
            context.update_flow('name', name)
            msg = f"What's {name}'s number?"
            speaker.say(msg)
            bridge.send_response(msg)
            bridge.send_state('idle')
            return "flow_continue"
    
    elif flow_type == 'learn_command':
        original_command = context.get_flow_data('command')
        
        # User is telling us what the command should do
        if any(word in command.lower() for word in ['no', 'never', 'cancel', 'forget']):
            speaker.say("Okay, I'll ignore that.")
            bridge.send_response("Okay, I'll ignore that.")
            context.clear_flow()
            bridge.send_state('idle')
            return "continue"
        
        # Try to map to existing intent or learn new pattern
        msg = f"Got it. I'll remember that '{original_command}' means {command}."
        speaker.say(msg)
        bridge.send_response(msg)
        
        # Save as custom command
        entity_memory.save_custom_command(original_command, command)
        context.clear_flow()
        bridge.send_state('idle')
        return "continue"
    
    elif flow_type == 'save_leetcode_mapping':
        # User is providing LeetCode username for a name
        name = context.get_flow_data('name')
        leetcode_username = command.strip()
        
        if leetcode and name:
            # Save the mapping
            leetcode.save_username_mapping(name, leetcode_username)
            
            # Check if this was for a comparison
            if context.get_flow_data('for_compare'):
                name1 = context.get_flow_data('compare_user1')
                name2 = context.get_flow_data('compare_user2')
                
                msg = f"Got it! Now comparing {name1} and {name2}..."
                speaker.say(msg)
                bridge.send_response(msg)
                
                # Resolve usernames
                user1 = leetcode.get_username_mapping(name1) or name1 if name1.lower() not in ['me', 'my'] else None
                user2 = leetcode.get_username_mapping(name2) or name2 if name2.lower() not in ['me', 'my'] else None
                
                # Do the comparison
                result = leetcode.compare_users(user1, user2)
                speaker.say(result)
                bridge.send_response(result)
            else:
                # Just showing stats
                msg = f"Got it! Fetching {name}'s stats..."
                speaker.say(msg)
                bridge.send_response(msg)
                
                result = leetcode.get_user_stats(leetcode_username)
                speaker.say(result)
                bridge.send_response(result)
            
            context.clear_flow()
            bridge.send_state('idle')
            return "continue"
        else:
            speaker.say("Something went wrong. Please try again.")
            bridge.send_response("Something went wrong. Please try again.")
            context.clear_flow()
            bridge.send_state('idle')
            return "continue"
    
    # Unknown flow type
    context.clear_flow()
    bridge.send_state('idle')
    return "continue"

def handle_multi_step(command, parser, speaker, system, whatsapp, 
                     bridge, context, entity_memory):
    """Handle multi-step commands."""
    steps = parser.parse_multi_step(command)
    
    if not steps:
        speaker.say("I couldn't understand that command.")
        bridge.send_response("I couldn't understand that command.")
        bridge.send_state('idle')
        return "continue"
    
    print(f"[ADVENT] Multi-step command: {len(steps)} steps")
    for i, step in enumerate(steps):
        print(f"  Step {i+1}: {step}")
    
    responses = []
    
    for step in steps:
        action = step['action']
        
        if action == 'open':
            target = step.get('target', '')
            response = system.open_app(f"open {target}")
            responses.append(response)
            time.sleep(2.0)  # Wait for app to open
            
        elif action == 'search':
            query = step.get('query', '')
            platform = step.get('platform', 'youtube')
            # Use pyautogui to search within the app
            import pyautogui
            if platform == 'whatsapp':
                pyautogui.hotkey('ctrl', 'f')
                time.sleep(0.5)
                pyautogui.write(query, interval=0.05)
                time.sleep(1.0)
                pyautogui.press('enter')
                responses.append(f"Searched for {query}")
            else:
                response = system.search_and_play(f"search {query} on {platform}")
                responses.append(response)
            time.sleep(1.5)
            
        elif action == 'text':
            contact = step.get('contact', '')
            message = step.get('message', '')
            
            # Check if contact exists
            if not whatsapp.memory.get_contact(contact.lower()):
                msg = f"I don't have {contact}'s number. Please save it first."
                speaker.say(msg)
                bridge.send_response(msg)
                bridge.send_state('idle')
                return "continue"
            
            # Type the message
            import pyautogui
            time.sleep(1.0)
            pyautogui.write(message, interval=0.03)
            time.sleep(0.5)
            pyautogui.press('enter')
            responses.append(f"Sent message to {contact}")
            
        elif action == 'type':
            text = step.get('text', '')
            response = system.type_text(f"type {text}")
            responses.append(response)
            
        elif action == 'play':
            # Already handled by search_and_play
            pass
    
    # Combine responses
    final_response = " Then ".join(responses) if responses else "Done."
    speaker.say(final_response)
    bridge.send_response(final_response)
    bridge.send_state('idle')
    return "continue"

def handle(intent, command, speaker, system, memory, style,
           tracker, focus, notifier, organiser, whatsapp,
           listener, clf, bridge, source='voice', context=None, 
           entity_memory=None, parser=None, recorder=None, 
           timer_mgr=None, clipboard=None, scheduler=None,
           reply_checker=None, file_finder=None, usage_reporter=None,
           motivational=None, sarcasm_mode=False, chatgpt=None, gemini=None,
           conversation=None, smart_writer=None, vision=None, leetcode=None):

    bridge.send_state('processing')
    response = ""
    
    # Check if we're in a conversation flow
    if context and context.is_flow_active():
        return handle_flow(context, command, speaker, listener, bridge, 
                          whatsapp, entity_memory, source, leetcode)

    # Check for multi-step commands
    if parser and parser.is_multi_step(command):
        return handle_multi_step(command, parser, speaker, system, whatsapp,
                                bridge, context, entity_memory)

    if intent == "open_app":
        response = system.open_app(command)
        app = system._extract_app_name(command)
        if app:
            memory.log_app(app)

    elif intent == "search_and_play":
        response = system.search_and_play(command)

    elif intent == "type_text":
        response = system.type_text(command)

    elif intent == "send_message":
        parsed  = system.parse_message_command(command)
        contact = parsed["contact"]
        message = parsed["message"]
        
        # Check if contact exists
        if contact and not whatsapp.memory.get_contact(contact.lower()):
            # Start a flow to save the contact
            msg = f"I don't know {contact}. What's their number?"
            speaker.say(msg)
            bridge.send_response(msg)
            context.start_flow('save_contact', {'name': contact, 'for_message': message})
            bridge.send_state('idle')
            return "flow_started"
        
        if not message and style.trained:
            message = style.generate_reply()
        
        if contact:
            response = whatsapp.send(contact, message)
        else:
            response = "Who should I message?"

    elif intent == "save_contact":
        name, number = whatsapp._parse_save_command(command)
        
        if name and number:
            response = whatsapp.save_contact(name, number)
        elif number and not name:
            # Just a number provided - might be in response to a question
            msg = "What's the name for this contact?"
            speaker.say(msg)
            bridge.send_response(msg)
            context.start_flow('save_contact', {'number': number})
            bridge.send_state('idle')
            return "flow_started"
        elif name and not number:
            # Just a name provided
            msg = f"What's {name}'s number?"
            speaker.say(msg)
            bridge.send_response(msg)
            context.start_flow('save_contact', {'name': name})
            bridge.send_state('idle')
            return "flow_started"
        else:
            msg = "What's the name?"
            speaker.say(msg)
            bridge.send_response(msg)
            context.start_flow('save_contact', {})
            bridge.send_state('idle')
            return "flow_started"

    elif intent == "screenshot":
        filepath = system.take_screenshot()
        response = f"Screenshot saved to screenshots folder."

    elif intent == "file_manage":
        folder = DESKTOP if "desktop" in command.lower() else DOWNLOADS
        response = organiser.organise_with_confirmation(folder, listener)

    elif intent == "check_notifications":
        response = notifier.check_now()

    elif intent == "help":
        # Check if asking for functions specifically
        if any(word in command.lower() for word in ['function', 'feature', 'abilit']):
            response = FUNCTIONS_SUMMARY
        # Check if asking specific help question
        elif any(word in command.lower() for word in ['how to', 'how do i', 'how can i', 'help me']):
            if gemini and gemini.is_available():
                # Use Gemini for specific help
                help_prompt = f"As ADVENT assistant, help the user with: {command}. Be concise and practical."
                response = gemini.send_prompt(help_prompt, use_history=False)
            else:
                response = HELP
        else:
            response = HELP

    elif intent == "startup_toggle":
        response = unregister() if is_registered() else register()

    elif intent == "greeting":
        import random
        # Check if it's a compliment
        compliments = ['good', 'nice', 'great', 'awesome', 'cool', 'well done', 'good job', 'thank', 'thanks']
        
        if any(word in command.lower() for word in compliments):
            if sarcasm_mode:
                response = random.choice([
                    "Oh, you're too kind. Really.",
                    "Wow, thanks. I'm blushing. Not really.",
                    "Flattery will get you everywhere. Or nowhere.",
                    "Thanks! I try. Sometimes."
                ])
            else:
                # Use Gemini for more natural thank you responses occasionally
                if gemini and gemini.is_available() and random.random() < 0.3:
                    response = gemini.send_prompt(f"Respond warmly and briefly to: {command}", use_history=False)
                else:
                    response = random.choice([
                        "Thanks! I'm learning from you.",
                        "Glad I could help!",
                        "Thank you! I'm getting better every day.",
                        "Appreciate it! Let me know if you need anything else.",
                        "You're welcome! Happy to assist.",
                        "Anytime! That's what I'm here for."
                    ])
        else:
            # Check if it's a question in greeting form
            if '?' in command or any(word in command.lower() for word in ['how are', 'how is', 'whats up', "what's up"]):
                if gemini and gemini.is_available():
                    # Use Gemini for conversational responses
                    response = gemini.send_chat_message(command)
                else:
                    response = TimeAwareness.get_greeting()
            else:
                # Time-aware greeting
                response = TimeAwareness.get_greeting()

    elif intent == "correct_me":
        bridge.send_state('idle')
        return "correct"

    elif intent == "train_me":
        bridge.send_state('idle')
        return "train"

    elif intent == "stop_listening":
        response = "Going to sleep."
        bridge.send_state('idle')
        speaker.say(response)
        bridge.send_response(response)
        memory.log(command, intent, response)
        return "sleep"

    elif "focus" in command.lower() or "distraction" in command.lower():
        response = focus.current_status()
    
    elif intent == "record_screen":
        if recorder:
            response = recorder.start_recording()
        else:
            response = "Screen recording not available."
    
    elif intent == "stop_recording":
        if recorder and recorder.is_recording():
            response = recorder.stop_recording()
        else:
            response = "Not currently recording."
    
    elif intent == "set_timer":
        if timer_mgr:
            duration, label = timer_mgr.parse_timer_command(command)
            if duration > 0:
                response = timer_mgr.set_timer(duration, label)
            else:
                response = "How long should the timer be?"
        else:
            response = "Timer feature not available."
    
    elif intent == "set_alarm":
        if timer_mgr:
            target_time, label = timer_mgr.parse_alarm_command(command)
            if target_time:
                response = timer_mgr.set_alarm(target_time, label)
            else:
                response = "What time should the alarm be?"
        else:
            response = "Alarm feature not available."
    
    elif intent == "clipboard_paste":
        if clipboard:
            # Check if asking for specific item
            num_match = re.search(r'(\d+)', command)
            index = int(num_match.group(1)) if num_match else 1
            response = clipboard.paste_previous(index)
        else:
            response = "Clipboard history not available."
    
    elif intent == "volume_control":
        cmd_lower = command.lower()
        if 'up' in cmd_lower or 'increase' in cmd_lower or 'louder' in cmd_lower:
            response = system.volume_up()
        elif 'down' in cmd_lower or 'decrease' in cmd_lower or 'quieter' in cmd_lower:
            response = system.volume_down()
        elif 'mute' in cmd_lower:
            response = system.mute_toggle()
        else:
            # Try to extract volume level
            match = re.search(r'(\d+)', command)
            if match:
                level = int(match.group(1))
                response = system.set_volume(level)
            else:
                response = "What volume level?"
    
    elif intent == "brightness_control":
        cmd_lower = command.lower()
        if 'up' in cmd_lower or 'increase' in cmd_lower or 'brighten' in cmd_lower:
            response = system.set_brightness(100)
        elif 'down' in cmd_lower or 'decrease' in cmd_lower or 'dim' in cmd_lower:
            response = system.set_brightness(30)
        else:
            # Try to extract brightness level
            match = re.search(r'(\d+)', command)
            if match:
                level = int(match.group(1))
                response = system.set_brightness(level)
            else:
                response = "What brightness level?"
    
    elif intent == "close_app":
        response = system.close_app(command)
    
    elif intent == "shutdown_pc":
        response = system.shutdown_pc()
    
    elif intent == "restart_pc":
        response = system.restart_pc()
    
    elif intent == "sleep_pc":
        response = system.sleep_pc()
    
    elif intent == "shutdown_advent":
        response = "Shutting down ADVENT."
        bridge.send_state('idle')
        speaker.say(response)
        bridge.send_response(response)
        memory.log(command, intent, response)
        memory.close()
        os._exit(0)
    
    elif intent == "schedule_message":
        if scheduler:
            # Parse the command to extract contact, message, and time
            # Extract contact
            contact_match = re.search(r'(?:to|message)\s+(\w+)', command.lower())
            # Extract time
            send_time = scheduler.parse_schedule_command(command)
            # Extract message (everything between contact and time indicators)
            message_match = re.search(r'(?:message|text|send)\s+(?:to\s+)?(\w+)\s+(.+?)\s+(?:at|in)', command.lower())
            
            if contact_match and send_time:
                contact = contact_match.group(1)
                message = message_match.group(2) if message_match else "Hello"
                response = scheduler.schedule_message(contact, message, send_time)
            else:
                response = "I need a contact, message, and time to schedule."
        else:
            response = "Message scheduling not available."
    
    elif intent == "check_reply":
        if reply_checker:
            contact = reply_checker.parse_reply_command(command)
            if contact:
                response = reply_checker.check_reply(contact)
            else:
                response = "Who should I check for replies?"
        else:
            response = "Reply checking not available."
    
    elif intent == "daily_report":
        if usage_reporter:
            if 'what did i do' in command.lower():
                response = usage_reporter.what_did_i_do_today()
            else:
                response = usage_reporter.daily_report()
        else:
            response = "Usage reporting not available."
    
    elif intent == "weekly_report":
        if usage_reporter:
            response = usage_reporter.weekly_report()
        else:
            response = "Usage reporting not available."
    
    elif intent == "search_file":
        if file_finder:
            filename = file_finder.parse_search_command(command)
            if filename:
                response = file_finder.search_file(filename)
                # Give time to search
                time.sleep(3)
                response = file_finder.get_results()
            else:
                response = "What file should I search for?"
        else:
            response = "File search not available."
    
    elif intent == "focus_mode":
        cmd_lower = command.lower()
        if 'on' in cmd_lower or 'enable' in cmd_lower or 'start' in cmd_lower:
            # Enable focus mode - silence notifications
            context.update_flow('focus_mode', True)
            response = "Focus mode enabled. Notifications silenced."
        else:
            context.update_flow('focus_mode', False)
            response = "Focus mode disabled. Notifications restored."
    
    elif intent == "change_skin":
        # Load available skins
        import json
        import random
        try:
            skins_file = os.path.join(os.path.dirname(__file__), 'widget', 'skins.json')
            with open(skins_file, 'r') as f:
                skins_data = json.load(f)
            
            skins = skins_data['skins']
            chosen_skin = random.choice(skins)
            
            # Save chosen skin
            entity_memory.db.save('current_skin', chosen_skin['id'])
            
            other_skins = [s['name'] for s in skins if s['id'] != chosen_skin['id']]
            response = f"Changed to {chosen_skin['name']} skin. If you don't like this one, try: {', '.join(other_skins[:3])}"
        except Exception:
            response = "Couldn't change skin. Widget skins not available."
    
    elif intent == "motivational_quote":
        if motivational:
            response = motivational.get_quote()
        else:
            response = "Stay motivated! You've got this."
    
    elif intent == "sarcasm_mode":
        cmd_lower = command.lower()
        if 'on' in cmd_lower or 'enable' in cmd_lower:
            context.update_flow('sarcasm_mode', True)
            response = "Oh great, sarcasm mode. Because that's what we needed."
        else:
            context.update_flow('sarcasm_mode', False)
            response = "Sarcasm mode off. Back to being nice."
    
    elif intent == "chatgpt_query":
        if chatgpt:
            # Extract the prompt from the command
            # Remove trigger words to get the actual prompt
            prompt_match = re.search(r'(?:ask chatgpt|send to chatgpt|chatgpt)\s+(.+)', command.lower())
            if prompt_match:
                prompt = prompt_match.group(1).strip()
                response = f"Sending to ChatGPT: '{prompt}'. Please wait..."
                speaker.say(response)
                bridge.send_response(response)
                bridge.send_state('processing')
                
                # Send to ChatGPT and get response
                result = chatgpt.send_prompt(prompt)
                response = result
            else:
                response = "What should I ask ChatGPT?"
        else:
            response = "ChatGPT integration not available."
    
    elif intent == "gemini_query":
        if gemini:
            # Extract the prompt from the command
            
            cmd_lower = command.lower()
            
            # Check for special commands first
            if 'status' in cmd_lower:
                response = gemini.get_api_status()
            elif 'clear history' in cmd_lower:
                response = gemini.clear_history()
            # Check for screen analysis FIRST (before extracting prompt)
            elif any(word in cmd_lower for word in ['analyze', 'check', 'look at', 'see']) and any(word in cmd_lower for word in ['screen', 'my screen', 'this screen']):
                response = "Let me analyze your screen..."
                speaker.say(response)
                bridge.send_response(response)
                bridge.send_state('processing')
                
                # Take screenshot
                filepath = system.take_screenshot()
                
                if filepath and os.path.exists(filepath):
                    # Analyze with Gemini
                    analysis_prompt = f"Analyze this screenshot and help: {command}. Provide detailed, actionable insights about what you see and what should be done."
                    result = gemini.analyze_image(filepath, analysis_prompt)
                    response = result
                else:
                    response = "Couldn't capture screenshot. Please try again."
            else:
                # Remove trigger words to get the actual prompt
                prompt_match = re.search(r'(?:ask gemini|hey gemini|gemini)\s+(?:to\s+)?(.+)', cmd_lower)
                
                # If no "gemini" keyword, use the whole command
                if prompt_match:
                    prompt = prompt_match.group(1).strip()
                else:
                    prompt = command.strip()
                
                # Determine the type of query
                if any(word in prompt for word in ['generate code', 'write code', 'create code', 'write a function', 'create a function', 'code for', 'code to']):
                    # Code generation
                    # Extract language if specified
                    lang_match = re.search(r'in\s+(python|java|javascript|cpp|c\+\+|c|ruby|go|rust|php|swift|kotlin)', prompt.lower())
                    language = lang_match.group(1) if lang_match else "python"
                    if language == "cpp" or language == "c++":
                        language = "C++"
                    
                    response = f"Generating {language} code..."
                    speaker.say(response)
                    bridge.send_response(response)
                    bridge.send_state('processing')
                    
                    result = gemini.generate_code(prompt, language)
                    response = result
                    
                elif any(word in prompt for word in ['explain', 'what does']):
                    # Code explanation
                    response = "Let me explain that..."
                    speaker.say(response)
                    bridge.send_response(response)
                    bridge.send_state('processing')
                    
                    result = gemini.send_prompt(prompt, use_history=False)
                    response = result
                    
                elif any(word in prompt for word in ['debug', 'fix', 'error']):
                    # Code debugging
                    response = "Let me help debug that..."
                    speaker.say(response)
                    bridge.send_response(response)
                    bridge.send_state('processing')
                    
                    result = gemini.debug_code(prompt)
                    response = result
                    
                elif any(word in prompt for word in ['improve', 'optimize', 'review']):
                    # Code improvement
                    response = "Reviewing code..."
                    speaker.say(response)
                    bridge.send_response(response)
                    bridge.send_state('processing')
                    
                    result = gemini.improve_code(prompt)
                    response = result
                    
                elif 'chat' in cmd_lower or 'talk' in cmd_lower or 'remember' in cmd_lower:
                    # Conversational mode with history
                    result = gemini.send_chat_message(prompt)
                    response = result
                    
                else:
                    # General query
                    result = gemini.send_prompt(prompt, use_history=False)
                    response = result
        else:
            response = "Gemini AI not available. Please configure API keys in .env file."
    
    elif intent == "set_name":
        if timer_mgr:
            # Extract name from the command
            name_match = re.search(r'(?:call me|my name is|address me as|refer to me as)\s+(\w+)', command.lower())
            if name_match:
                name = name_match.group(1)
                response = timer_mgr.set_user_name(name)
                # Also save to memory
                entity_memory.db.save('user_name', name)
            else:
                response = "What should I call you?"
        else:
            response = "Name setting not available."
    
    # ═══════════════════════════════════════════════════════════════════
    # NEW CONVERSATIONAL & SMART FEATURES
    # ═══════════════════════════════════════════════════════════════════
    
    elif intent == "chat_mode":
        # Natural conversation mode - just talk
        response = conversation.chat(command)
    
    elif intent == "debate_mode":
        # Start debate mode
        topic_match = re.search(r'debate (?:about |on )?(.+)', command.lower())
        topic = topic_match.group(1) if topic_match else "this topic"
        response = conversation.start_debate(topic)
    
    elif intent == "vent_mode":
        # Vent mode - just listen empathetically
        response = conversation.vent_mode(command)
    
    elif intent == "exit_mode":
        # Exit special mode
        response = conversation.exit_mode()
    
    # ─── SMART WRITING ─────────────────────────────────────────────────
    
    elif intent == "draft_whatsapp":
        # Extract conversation from command
        conv_match = re.search(r'(?:reply to|respond to|draft reply for)\s+(.+)', command, re.IGNORECASE)
        if conv_match:
            conversation_text = conv_match.group(1)
            response = smart_writer.draft_whatsapp_reply(conversation_text)
        else:
            response = "Paste the conversation you want to reply to."
    
    elif intent == "draft_email":
        # Extract email details
        purpose_match = re.search(r'email (?:to |saying |about )?(.+)', command, re.IGNORECASE)
        if purpose_match:
            purpose = purpose_match.group(1)
            response = smart_writer.draft_email(purpose)
        else:
            response = "What should the email say?"
    
    elif intent == "rewrite_text":
        # Extract text and tone
        tone_match = re.search(r'(?:make this |rewrite (?:this )?(?:in )?)(casual|formal|professional|friendly)', command, re.IGNORECASE)
        tone = tone_match.group(1) if tone_match else "casual"
        response = f"Paste the text you want rewritten in {tone} tone, then I'll rewrite it."
    
    elif intent == "structure_notes":
        # Extract notes
        notes_match = re.search(r'(?:structure|organize|format)\s+(?:these\s+)?(?:notes\s+)?(.+)', command, re.IGNORECASE)
        if notes_match:
            notes = notes_match.group(1)
            response = smart_writer.structure_notes(notes)
        else:
            response = "Tell me your notes and I'll structure them."
    
    elif intent == "write_cover_letter":
        # Extract job info
        job_match = re.search(r'cover letter (?:for |about )?(.+)', command, re.IGNORECASE)
        if job_match:
            job_info = job_match.group(1)
            response = smart_writer.write_cover_letter(job_info, "your background")
        else:
            response = "What job is the cover letter for?"
    
    elif intent == "write_cold_email":
        # Extract purpose
        purpose_match = re.search(r'cold email (?:for |about )?(.+)', command, re.IGNORECASE)
        if purpose_match:
            purpose = purpose_match.group(1)
            response = smart_writer.write_cold_email(purpose)
        else:
            response = "What's the cold email for?"
    
    elif intent == "write_linkedin":
        # Extract purpose
        purpose_match = re.search(r'linkedin (?:message |for |about )?(.+)', command, re.IGNORECASE)
        if purpose_match:
            purpose = purpose_match.group(1)
            response = smart_writer.write_linkedin_message(purpose)
        else:
            response = "What's the LinkedIn message for?"
    
    # ─── VISION & SCREEN ANALYSIS ──────────────────────────────────────
    
    elif intent == "analyze_screen":
        # Analyze current screen
        question_match = re.search(r'(?:screen|analyze).+?(?:and |to )?(.+)', command, re.IGNORECASE)
        question = question_match.group(1) if question_match else "What's on my screen?"
        response = vision.analyze_screen(question)
    
    elif intent == "read_image":
        # Read/OCR image
        response = "Take a screenshot or provide image path, and I'll read it."
    
    elif intent == "explain_error":
        # Explain error on screen
        response = vision.explain_error()
    
    elif intent == "summarize_article":
        # Summarize article/page
        response = vision.summarize_article()
    
    elif intent == "ui_guidance":
        # Guide user through UI
        task_match = re.search(r'(?:how do i |what should i |where do i |help me )(.+)', command, re.IGNORECASE)
        task = task_match.group(1) if task_match else "navigate this UI"
        response = vision.ui_guidance(task)
    
    # ─── LEETCODE INTEGRATION ──────────────────────────────────────────
    
    elif intent == "leetcode_explain":
        # Explain LeetCode problem
        response = "Paste the problem text and I'll explain it in simple terms."
    
    elif intent == "leetcode_approach":
        # Suggest approach
        response = "Paste the problem and I'll suggest an approach to solve it."
    
    elif intent == "leetcode_solution":
        # Generate solution
        lang_match = re.search(r'(?:in |using )(python|java|cpp|c\+\+|javascript)', command, re.IGNORECASE)
        language = lang_match.group(1) if lang_match else "python"
        response = f"Paste the problem and I'll write a {language} solution."
    
    elif intent == "leetcode_debug":
        # Debug solution
        response = "Paste your code and the error, and I'll help debug it."
    
    elif intent == "leetcode_optimize":
        # Optimize solution
        response = "Paste your code and I'll suggest optimizations."
    
    elif intent == "leetcode_pattern":
        # Identify pattern
        response = "Paste the problem and I'll identify the pattern/category."
    
    elif intent == "leetcode_stats":
        # Get LeetCode statistics (own or other users)
        if leetcode:
            # Check if asking for someone else's stats
            # Try multiple patterns to extract the name
            username_match = re.search(r'(?:stats?|statistics)\s+(?:of|for)\s+(\w+)', command, re.IGNORECASE)
            if not username_match:
                username_match = re.search(r'(\w+)(?:\'s)?\s+(?:leetcode\s+)?stats?', command, re.IGNORECASE)
            
            if username_match:
                name = username_match.group(1)
                # Check if it's a common word that's not a username
                if name.lower() not in ['my', 'me', 'own', 'leetcode', 'stats', 'statistics', 'show', 'tell', 'check']:
                    # First check if we have a saved mapping for this name
                    leetcode_username = leetcode.get_username_mapping(name)
                    
                    if not leetcode_username:
                        # No saved mapping - try the name directly first
                        result = leetcode.get_user_stats(name)
                        
                        # If it's a tuple, username not found - ask for it
                        if isinstance(result, tuple) and result[0] == "NEEDS_USERNAME":
                            msg = f"I don't know {name}'s LeetCode username. What is it?"
                            speaker.say(msg)
                            bridge.send_response(msg)
                            context.start_flow('save_leetcode_mapping', {'name': name})
                            bridge.send_state('idle')
                            return "flow_started"
                        else:
                            # It worked! Save the mapping for next time
                            leetcode.save_username_mapping(name, name)
                            response = result
                    else:
                        # Use saved mapping
                        response = leetcode.get_user_stats(leetcode_username)
                else:
                    response = leetcode.get_user_stats()
            else:
                response = leetcode.get_user_stats()
        else:
            response = "LeetCode integration not available."
    
    elif intent == "leetcode_submissions":
        # Get recent submissions
        if leetcode:
            response = leetcode.get_recent_submissions()
        else:
            response = "LeetCode integration not available."
    
    elif intent == "leetcode_daily":
        # Get daily challenge
        if leetcode:
            response = leetcode.get_daily_challenge()
        else:
            response = "LeetCode integration not available."
    
    elif intent == "leetcode_recommend":
        # Recommend problems
        if leetcode:
            # Extract difficulty and topic
            diff_match = re.search(r'(easy|medium|hard)', command, re.IGNORECASE)
            difficulty = diff_match.group(1).lower() if diff_match else "medium"
            
            topic_match = re.search(r'(?:on|about|for)\s+(\w+)', command, re.IGNORECASE)
            topic = topic_match.group(1) if topic_match else ""
            
            response = leetcode.recommend_problems(difficulty, topic)
        else:
            response = "LeetCode integration not available."
    
    elif intent == "set_leetcode_username":
        # Set LeetCode username
        if leetcode:
            username_match = re.search(r'(?:username|is|account)\s+(\w+)', command, re.IGNORECASE)
            if username_match:
                username = username_match.group(1)
                response = leetcode.set_username(username)
            else:
                response = "What's your LeetCode username?"
        else:
            response = "LeetCode integration not available."
    
    elif intent == "leetcode_compare":
        # Compare LeetCode stats between users
        if leetcode:
            # Extract usernames - patterns like "compare bob and george" or "compare me with bob"
            compare_match = re.search(r'compare\s+(\w+)\s+(?:and|with|vs)\s+(\w+)', command, re.IGNORECASE)
            
            if compare_match:
                name1 = compare_match.group(1)
                name2 = compare_match.group(2)
                
                # Check if we need to ask for usernames
                need_user1 = False
                need_user2 = False
                
                # Handle user 1
                if name1.lower() in ['me', 'my']:
                    user1 = None  # Will use configured username
                else:
                    # Check for saved mapping
                    user1 = leetcode.get_username_mapping(name1)
                    if not user1:
                        need_user1 = True
                
                # Handle user 2
                if name2.lower() in ['me', 'my']:
                    user2 = None  # Will use configured username
                else:
                    # Check for saved mapping
                    user2 = leetcode.get_username_mapping(name2)
                    if not user2:
                        need_user2 = True
                
                # If we need any username, ask for the first missing one
                if need_user1:
                    msg = f"I don't know {name1}'s LeetCode username. What is it?"
                    speaker.say(msg)
                    bridge.send_response(msg)
                    context.start_flow('save_leetcode_mapping', {
                        'name': name1,
                        'for_compare': True,
                        'compare_user1': name1,
                        'compare_user2': name2
                    })
                    bridge.send_state('idle')
                    return "flow_started"
                elif need_user2:
                    msg = f"I don't know {name2}'s LeetCode username. What is it?"
                    speaker.say(msg)
                    bridge.send_response(msg)
                    context.start_flow('save_leetcode_mapping', {
                        'name': name2,
                        'for_compare': True,
                        'compare_user1': name1,
                        'compare_user2': name2
                    })
                    bridge.send_state('idle')
                    return "flow_started"
                else:
                    # We have both usernames, do the comparison
                    response = leetcode.compare_users(user1, user2)
            else:
                response = "Say: compare [username1] and [username2]"
        else:
            response = "LeetCode integration not available."

    else:
        # Unknown command - Use Gemini AI to understand and respond intelligently

        if gemini and gemini.is_available():
            # Check if it's a code-related request
            code_keywords = ['write code', 'generate code', 'create code', 'code for', 'function to', 
                           'program to', 'script to', 'reverse', 'sort', 'search', 'algorithm',
                           'linkedlist', 'linked list', 'binary tree', 'array', 'string']
            
            # Check if it's asking for explanation or help
            help_keywords = ['what is', 'explain', 'how to', 'tell me about', 'what does', 
                           'help me', 'show me', 'teach me']
            
            # Check if it's asking to analyze screen/code
            analyze_keywords = ['analyze', 'debug', 'check', 'review', 'look at', 'see', 
                              'screen', 'error', 'issue', 'problem', 'fix']
            
            cmd_lower = command.lower()
            
            # Handle code generation requests naturally
            if any(keyword in cmd_lower for keyword in code_keywords):
                # Extract language if mentioned
                lang_match = re.search(r'in\s+(python|java|javascript|cpp|c\+\+|c|ruby|go|rust|php|swift|kotlin)', cmd_lower)
                language = lang_match.group(1) if lang_match else "python"
                if language == "cpp" or language == "c++":
                    language = "C++"
                
                response = f"Let me write that {language} code for you..."
                speaker.say(response)
                bridge.send_response(response)
                bridge.send_state('processing')
                
                result = gemini.generate_code(command, language)
                response = result
                
            # Handle screen analysis requests
            elif any(keyword in cmd_lower for keyword in analyze_keywords) and ('screen' in cmd_lower or 'code' in cmd_lower):
                response = "Let me analyze that for you..."
                speaker.say(response)
                bridge.send_response(response)
                bridge.send_state('processing')
                
                # Take screenshot first
                screenshot_path = system.take_screenshot()
                if "Screenshot saved" in screenshot_path:
                    # Extract the path from the response
                    import glob
                    screenshots = glob.glob(os.path.join(os.path.expanduser("~"), "Desktop", "screenshots", "*.png"))
                    if screenshots:
                        latest_screenshot = max(screenshots, key=os.path.getctime)
                        # Analyze with Gemini
                        analysis_prompt = f"Analyze this screenshot and {command}. Provide detailed insights."
                        result = gemini.analyze_image(latest_screenshot, analysis_prompt)
                        response = result
                    else:
                        response = "Couldn't capture screenshot. Please try again."
                else:
                    response = "Couldn't capture screenshot. Please try again."
                    
            # Handle explanation/help requests
            elif any(keyword in cmd_lower for keyword in help_keywords):
                response = "Let me help you with that..."
                speaker.say(response)
                bridge.send_response(response)
                bridge.send_state('processing')
                
                result = gemini.send_prompt(command, use_history=False)
                response = result
                
            # Handle general conversation with context
            else:
                # Use Gemini for intelligent conversation
                result = gemini.send_chat_message(command)
                response = result
        else:
            # Fallback if Gemini not available
            msg = f"I'm not sure what '{command}' means. Want to teach me?"
            speaker.say(msg)
            bridge.send_response(msg)
            context.start_flow('learn_command', {'command': command})
            bridge.send_state('idle')
            return "flow_started"

    bridge.send_state('speaking')
    speaker.say(response)
    bridge.send_response(response)
    memory.log(command, intent, response)
    bridge.send_state('idle')
    return "continue"

def main():
    print("=" * 44)
    print("        A D V E N T  —  Booting up")
    print("=" * 44)

    memory    = Memory()
    speaker   = Speaker()
    listener  = Listener()
    clf       = Classifier()
    style     = StyleModel()
    parser    = CommandParser()
    context   = ConversationContext()
    entity_memory = EntityMemory(memory)
    system    = SystemController()
    whatsapp  = WhatsApp(memory)
    recorder  = ScreenRecorder()
    clipboard = ClipboardManager()
    scheduler = MessageScheduler(whatsapp, speaker)
    reply_checker = ReplyChecker(memory)
    file_finder = FileFinder()
    usage_reporter = UsageReporter(memory)
    motivational = MotivationalQuotes()
    chatgpt = ChatGPTHelper()
    gemini = GeminiHelper()
    
    # NEW: Advanced conversational and smart features
    conversation = ConversationManager(gemini)
    smart_writer = SmartWriter(gemini)
    vision = VisionAssistant(gemini, system)
    leetcode = LeetCodeHelper(gemini)
    
    tracker   = AppTracker(memory, speaker, listener)
    focus     = FocusMonitor(speaker, memory)
    notifier  = NotificationWatcher(speaker, memory)
    organiser = FileOrganiser(speaker, memory)
    
    # Sarcasm mode flag
    sarcasm_mode = context.get_flow_data('sarcasm_mode') or False

    bridge = BridgeServer()
    
    # Now create timer_mgr with bridge
    timer_mgr = TimerManager(speaker, bridge)
    
    # Load saved user name
    saved_name = memory.get('user_name')
    if saved_name:
        timer_mgr.set_user_name(saved_name)
    
    # Start clipboard monitoring
    clipboard.start_monitoring()
    
    # Start timer update thread
    def timer_update_loop():
        while True:
            time.sleep(1)  # Update every second
            if timer_mgr:
                timers = timer_mgr.get_active_timers_for_display()
                bridge.send_timer_update(timers)
    
    threading.Thread(target=timer_update_loop, daemon=True).start()

    # Widget click → directly triggers listener
    bridge.on_activate(listener.trigger)

    # When listener trigger fires → notify bridge to update state
    listener.on_trigger(lambda: bridge.send_state('listening'))

    # Sleep/Quit from widget action menu
    sleep_event = threading.Event()

    def _on_sleep():
        print("[ADVENT] Sleep requested from widget.")
        sleep_event.set()
        bridge.send_state('idle')
        speaker.say("Going to sleep.")

    def _on_quit():
        print("[ADVENT] Quit requested from widget.")
        bridge.send_state('idle')
        speaker.say("ADVENT going offline.")
        memory.close()
        os._exit(0)

    bridge.on_sleep(_on_sleep)
    bridge.on_quit(_on_quit)

    bridge.start()
    time.sleep(0.6)
    launch_widget()

    focus.start()
    notifier.start()

    recent = memory.get_recent(3)
    if recent:
        print("[ADVENT] Last 3 interactions:")
        for ts, cmd, intent, resp in recent:
            print(f"  [{ts[:16]}] '{cmd}' -> {intent}")

    # Start in idle — NOT listening
    bridge.send_state('idle')
    
    # Simple startup message
    speaker.say("ADVENT online.")

    while True:
        try:
            # ── IDLE STATE — wait for voice trigger OR chat message ──
            bridge.send_state('idle')

            # Use a polling loop to check both voice triggers and chat input
            command = None
            source  = 'voice'

            listener._triggered.clear()
            print("[ADVENT] Waiting... (press ctrl+space or click reactor)")

            while True:
                if sleep_event.is_set():
                    sleep_event.clear()
                    break

                chat_msg = bridge.get_chat(timeout=0.2)
                if chat_msg:
                    command = chat_msg
                    source  = 'chat'
                    print(f"[ADVENT] Chat input: '{command}'")
                    bridge.send_state('processing')
                    break

                if listener._triggered.is_set():
                    if listener._on_trigger_cb:
                        try: listener._on_trigger_cb()
                        except Exception: pass
                    text = listener._listen_and_transcribe()
                    if text:
                        print(f"[ADVENT] You said: '{text}'")
                        command = text
                        source  = 'voice'
                    break

            if not command:
                bridge.send_state('idle')
                continue

            # Resolve pronouns using conversation context
            original_command = command
            command = context.resolve_pronoun(command)
            if command != original_command:
                print(f"[ADVENT] Resolved '{original_command}' to '{command}'")

            # Check for custom commands first
            custom_cmd = entity_memory.get_custom_command(command)
            if custom_cmd:
                print(f"[ADVENT] Found custom command: {custom_cmd}")
                # Execute the custom command
                custom_action = custom_cmd.get('action', '')
                # Re-process as if user said the action
                command = custom_action
                print(f"[ADVENT] Executing custom action: '{command}'")

            intent = clf.predict(command)
            print(f"[ADVENT] '{command}' -> {intent}  (source: {source})")
            
            # Update context with this command
            context.update_context_from_command(command, intent)

            if intent == "correct_me":
                last_command = context.last_command
                last_intent = context.last_intent
                correction_flow(last_command, last_intent, speaker, listener, clf, bridge, source)
                bridge.send_state('idle')
                continue

            if intent == "train_me":
                teach_flow(speaker, listener, clf, bridge, source)
                bridge.send_state('idle')
                continue

            # Update sarcasm mode
            sarcasm_mode = context.get_flow_data('sarcasm_mode') or False
            
            result = handle(intent, command, speaker, system, memory, style,
                           tracker, focus, notifier, organiser, whatsapp,
                           listener, clf, bridge, source, context, 
                           entity_memory, parser, recorder, timer_mgr, clipboard,
                           scheduler, reply_checker, file_finder, usage_reporter,
                           motivational, sarcasm_mode, chatgpt, gemini,
                           conversation, smart_writer, vision, leetcode)

            if result not in ("sleep", "correct", "train", "flow_started", "flow_continue"):
                context.set_last_command(command, intent)

        except KeyboardInterrupt:
            print("\n[ADVENT] Shutting down.")
            focus.stop()
            notifier.stop()
            bridge.send_state('idle')
            speaker.say("ADVENT going offline.")
            memory.close()
            break
        except Exception as e:
            print(f"[ADVENT] Error: {e}")
            import traceback
            traceback.print_exc()
            bridge.send_state('error')
            time.sleep(1)
            bridge.send_state('idle')

if __name__ == "__main__":
    main()
