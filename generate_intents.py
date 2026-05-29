import json

# Create comprehensive training data with 10+ examples per intent
patterns_map = {
    'open_app': ['open chrome', 'open whatsapp', 'launch chrome', 'launch whatsapp', 'start spotify', 'run calculator', 'open vs code', 'open youtube', 'launch telegram', 'start chrome', 'run whatsapp'],
    'send_message': ['text alice hello', 'message bob good morning', 'text someone something', 'whatsapp mom hi', 'send message to dad', 'text charlie hey', 'message diana good evening', 'text eve hi', 'message frank hello', 'whatsapp dad hey'],
    'greeting': ['hello', 'hi', 'good morning', 'thanks', 'thank you', 'hey', 'good evening', 'hi there', 'hello advent', 'hey buddy', 'good afternoon', 'greetings'],
    'volume_control': ['volume up', 'mute', 'louder', 'volume down', 'set volume to 50', 'unmute', 'quieter', 'increase volume', 'decrease volume', 'turn up volume'],
    'close_app': ['close chrome', 'quit spotify', 'close whatsapp', 'exit chrome', 'close it', 'quit chrome', 'exit whatsapp', 'close spotify', 'quit whatsapp', 'exit spotify'],
    'sleep_pc': ['sleep my pc', 'sleep my laptop', 'put my computer to sleep', 'sleep my computer', 'put my laptop to sleep', 'sleep computer'],
    'daily_report': ['daily report', 'what did i do today', 'todays activity', 'show me todays report', 'my activity today', 'today report', 'what happened today'],
    'motivational_quote': ['motivate me', 'inspire me', 'give me motivation', 'motivational quote', 'need motivation', 'inspire', 'motivate'],
    'search_and_play': ['play lofi', 'search ncs on spotify', 'play music on youtube', 'search lofi on youtube', 'play it', 'play that', 'play lofi on youtube', 'search and play', 'play music', 'search music'],
    'help': ['help', 'what can you do', 'state your functions', 'list your features', 'show me commands', 'what are your capabilities', 'help me', 'show features'],
    'shutdown_advent': ['advent shutdown', 'quit advent', 'close advent', 'exit advent', 'shutdown advent', 'stop advent'],
    'schedule_message': ['schedule message to mom at 8 am', 'send message later', 'schedule text to alice', 'schedule message to alice at 7 pm', 'send message at 5 pm'],
    'check_reply': ['did alice reply', 'has charlie replied', 'any reply from mom', 'check replies', 'did anyone reply', 'check for replies'],
    'weekly_report': ['weekly report', 'this weeks activity', 'show me weekly report', 'weekly usage', 'this week report', 'week activity'],
    'search_file': ['search for file resume', 'find file called project', 'where is my document', 'locate file notes', 'find file', 'search file'],
    'focus_mode': ['focus mode on', 'enable focus mode', 'focus mode off', 'disable focus mode', 'start focus mode', 'stop focus mode'],
    'change_skin': ['change widget skin', 'change theme', 'switch skin', 'new skin', 'different theme', 'change appearance'],
    'sarcasm_mode': ['sarcasm mode on', 'be sarcastic', 'sarcasm mode off', 'stop being sarcastic', 'roast me', 'enable sarcasm'],
    'screenshot': ['take a screenshot', 'capture my screen', 'screenshot now', 'take screenshot', 'capture screen', 'snap screen'],
    'record_screen': ['record screen', 'start recording', 'record my screen', 'begin recording', 'start screen recording', 'record'],
    'stop_recording': ['stop recording', 'end recording', 'finish recording', 'stop screen recording', 'end screen recording'],
    'set_timer': ['set timer for 5 minutes', 'timer for 10 minutes', 'countdown 5 minutes', 'set a timer', 'start timer', 'create timer'],
    'set_alarm': ['set alarm for 7 am', 'alarm at 7:30', 'wake me up at 8', 'set alarm', 'create alarm', 'alarm for 9'],
    'clipboard_paste': ['paste what i copied', 'paste previous', 'paste from clipboard', 'clipboard history', 'paste last', 'paste earlier'],
    'brightness_control': ['brightness up', 'brightness down', 'set brightness to 70', 'dim screen', 'brighten screen', 'increase brightness'],
    'shutdown_pc': ['shutdown my laptop', 'shutdown my computer', 'turn off my pc', 'power off my laptop', 'shutdown computer', 'turn off laptop'],
    'restart_pc': ['restart my laptop', 'restart my computer', 'reboot my pc', 'reboot my laptop', 'restart computer', 'reboot computer'],
    'save_contact': ['save alice number 9876543210', 'add contact charlie', 'save number', 'save contact', 'remember number', 'add number'],
    'correct_me': ['that was wrong', 'incorrect', 'you misunderstood', 'wrong intent', 'correct that', 'that is wrong'],
    'train_me': ['learn this', 'teach you something', 'remember this command', 'train on this', 'learn command', 'teach this'],
    'check_notifications': ['check notifications', 'any notifications', 'what notifications', 'check messages', 'any messages', 'show notifications'],
    'startup_toggle': ['start with windows', 'run on startup', 'add to startup', 'boot with windows', 'enable startup', 'startup'],
    'stop_listening': ['go to sleep', 'bye advent', 'stop listening', 'goodbye advent', 'sleep now', 'bye'],
    'file_manage': ['organize my downloads', 'clean up my files', 'sort my files', 'organize desktop', 'clean downloads', 'sort downloads'],
    'type_text': ['type hello world', 'write something', 'type good morning', 'write hello', 'type text', 'write text'],
    'unknown': ['blah blah', 'random words', 'test test', 'nothing', 'gibberish', 'nonsense'],
    # LeetCode Integration
    'leetcode_stats': ['my leetcode stats', 'leetcode statistics', 'how many problems solved', 'my leetcode progress', 'show my stats', 'leetcode profile', 'leetcode stats of bob', 'show stats of george', 'tell me about bob leetcode', 'check alice stats', 'bob leetcode stats', 'stats for george', 'tell me george leetcode', 'about bob leetcode', 'what are leetcode stats of bob', 'what is george leetcode stats'],
    'leetcode_submissions': ['recent submissions', 'my recent leetcode', 'last submissions', 'submission history', 'what did i solve recently'],
    'leetcode_daily': ['daily challenge', 'todays leetcode', 'daily problem', 'leetcode daily', 'todays challenge'],
    'leetcode_recommend': ['recommend problems', 'suggest leetcode problems', 'what should i solve', 'problem recommendations', 'next problem'],
    'set_leetcode_username': ['set leetcode username', 'connect leetcode account', 'my leetcode is', 'leetcode username', 'add leetcode account'],
    'leetcode_compare': ['compare bob and george', 'compare me with bob', 'leetcode stats of bob vs george', 'compare leetcode stats', 'who solved more problems', 'compare my stats with bob', 'compare bob vs george', 'stats comparison'],
    # Vision & Screen Analysis
    'analyze_screen': ['analyze my screen', 'what is on my screen', 'check my screen', 'look at my screen', 'see my screen', 'analyze screen and tell me', 'whats on screen'],
    'explain_error': ['explain this error', 'what is this error', 'debug this error', 'help with error', 'error on screen', 'diagnose error'],
    'summarize_article': ['summarize this article', 'summarize this page', 'tldr this', 'quick summary', 'summarize screen'],
    'ui_guidance': ['what should i click', 'how do i do this', 'guide me through', 'where do i click', 'help me navigate']
}

intents = {'intents': []}
for tag, patterns in patterns_map.items():
    intents['intents'].append({'tag': tag, 'patterns': patterns})

with open('data/intents.json', 'w') as f:
    json.dump(intents, f, indent=2)

total_examples = sum(len(i['patterns']) for i in intents['intents'])
print(f'Created {len(intents["intents"])} intents with {total_examples} total examples')

