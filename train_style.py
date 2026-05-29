"""
ADVENT Style Training Module

This module trains ADVENT to generate replies in your personal writing style.
It analyzes your WhatsApp chat exports to learn how you communicate.

HOW TO USE:
-----------

1. Export WhatsApp Chats:
   - Open WhatsApp on your phone
   - Go to a chat with a friend
   - Tap the three dots ? More ? Export chat
   - Choose "Without Media"
   - Save the .txt file to your computer

2. Place Chat Files:
   - Put all exported chat .txt files in a folder
   - Example: C:\Users\YourName\Downloads\

3. Update the paths below:
   - Replace the example paths with your actual file paths
   - Add as many chat files as you want (more data = better results)

4. Set Your Name:
   - Replace "YourName" with your actual name as it appears in chats

5. Run Training:
   - python train_style.py

EXAMPLE CHAT FILE FORMAT:
--------------------------
The WhatsApp export should look like:
[01/01/2024, 10:30:45] YourName: Hey, how are you?
[01/01/2024, 10:31:12] Friend: Good! You?
[01/01/2024, 10:31:45] YourName: Doing great, thanks!

The script will extract only YOUR messages to learn your style.
"""

from brain.style import StyleModel

# Initialize the style model
style = StyleModel()

# OPTION 1: Train from multiple chat exports (RECOMMENDED)
# More chat data = better style learning
# Uncomment and update the paths below:

# style.train_from_multiple([
#     r"C:\Users\YourName\Downloads\WhatsApp_Chat_Friend1.txt",
#     r"C:\Users\YourName\Downloads\WhatsApp_Chat_Friend2.txt",
#     r"C:\Users\YourName\Downloads\WhatsApp_Chat_Friend3.txt",
#     r"C:\Users\YourName\Downloads\WhatsApp_Chat_Friend4.txt",
# ], your_name="YourName")  # Replace "YourName" with your actual name


# OPTION 2: Train from a single chat export
# Uncomment and update the path below:

# style.train_from_export(
#     r"C:\Users\YourName\Downloads\WhatsApp_Chat.txt",
#     your_name="YourName"  # Replace "YourName" with your actual name
# )


# Test the trained model
# Uncomment after training to see sample replies in your style:

# print("\nSample replies in your style:")
# for reply in style.get_sample_replies(5):
#     print(f"  ? {reply}")


# TIPS FOR BEST RESULTS:
# -----------------------
# 1. Use at least 3-5 different chat exports
# 2. Choose chats where you were actively conversing (not just "ok", "yes")
# 3. More messages = better style learning (aim for 500+ messages total)
# 4. Make sure your name is spelled exactly as it appears in the chats
# 5. The model will ignore messages from other people automatically


# TROUBLESHOOTING:
# ----------------
# - "No messages found": Check that your_name matches exactly (case-sensitive)
# - "File not found": Verify the file paths are correct
# - "Not enough data": Export more chats or use longer conversations


if __name__ == "__main__":
    print("="*70)
    print("ADVENT Style Training")
    print("="*70)
    print("\nThis script trains ADVENT to reply in your personal style.")
    print("\nSTEPS:")
    print("1. Export WhatsApp chats (Settings ? Chats ? Export chat)")
    print("2. Update the file paths in this script")
    print("3. Set your name in the your_name parameter")
    print("4. Uncomment the training code above")
    print("5. Run: python train_style.py")
    print("\nFor detailed instructions, see the comments at the top of this file.")
    print("="*70)
