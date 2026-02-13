import pygame
import speech_recognition as sr
import subprocess
import pyautogui
import pygetwindow as gw
from gtts import gTTS
import playsound
import os
import psutil
import time

# DialoGPT imports
from transformers import AutoModelForCausalLM, AutoTokenizer
import torch

from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume

# Initialize pygame for animation
pygame.init()
window_width, window_height = 400, 400
screen = pygame.display.set_mode((window_width, window_height))
pygame.display.set_caption("Jarvis - AI Assistant")
font = pygame.font.SysFont('Arial', 20)

# Password setup
password = "1234"
authenticated = False

# DialoGPT setup
tokenizer = AutoTokenizer.from_pretrained("microsoft/DialoGPT-medium")
model = AutoModelForCausalLM.from_pretrained("microsoft/DialoGPT-medium")
chat_history_ids = None  # For tracking the conversation context

# TTS function
def play_tts(text, slow=False):
    tts = gTTS(text=text, lang='en', slow=slow)
    tts.save("jarvis_response.mp3")
    playsound.playsound("jarvis_response.mp3")
    os.remove("jarvis_response.mp3")

def open_app(app_name):
    print(f"🚀 Opening {app_name}")
    play_tts(f"Opening {app_name}")
    try:
        if not app_name.endswith('.exe'):
            app_name += '.exe'
        subprocess.Popen(app_name)
    except Exception as e:
        print(f"❌ Failed to open {app_name}: {e}")
        play_tts(f"Could not open {app_name}")

def close_app(app_name):
    print(f"❌ Closing {app_name}")
    play_tts(f"Closing {app_name}")
    for proc in psutil.process_iter(['pid', 'name']):
        if app_name.lower() in proc.info['name'].lower():
            os.system(f"taskkill /PID {proc.info['pid']} /F")
            return
    print(f"⚠️ {app_name} not found.")
    play_tts(f"Could not find {app_name}")

def set_volume(command):
    try:
        if "50" in command:
            level = 50
        elif "100" in command:
            level = 100
        elif "low" in command or "10" in command:
            level = 10
        else:
            level = 50

        devices = AudioUtilities.GetSpeakers()
        interface = devices.Activate(IAudioEndpointVolume._iid_, 1, None)
        volume = interface.QueryInterface(IAudioEndpointVolume)
        volume.SetMasterVolumeLevelScalar(level / 100.0, None)
        play_tts(f"Volume set to {level} percent")
    except Exception as e:
        print(f"❌ Volume error: {e}")
        play_tts("Could not change volume")

# DialoGPT response
def ask_dialoGPT(text):
    global chat_history_ids
    inputs = tokenizer.encode(text + tokenizer.eos_token, return_tensors="pt")
    bot_input_ids = torch.cat([chat_history_ids, inputs], dim=-1) if chat_history_ids is not None else inputs
    chat_history_ids = model.generate(bot_input_ids, max_length=1000, pad_token_id=tokenizer.eos_token_id)
    reply = tokenizer.decode(chat_history_ids[:, bot_input_ids.shape[-1]:][0], skip_special_tokens=True)
    return reply

def authenticate_user():
    recognizer = sr.Recognizer()
    mic = sr.Microphone()

    while True:
        with mic as source:
            recognizer.adjust_for_ambient_noise(source)
            print("🎤 Listening for password...")
            audio = recognizer.listen(source)

        try:
            command = recognizer.recognize_google(audio).lower()
            print(f"✅ You said: {command}")
            if command == password:
                global authenticated
                authenticated = True
                print("✅ Authenticated!")
                play_tts("Authentication successful.")
                break
            else:
                print("❌ Wrong password.")
                play_tts("Wrong password, try again.")
        except:
            play_tts("Didn't catch that.")

def start_listening():
    recognizer = sr.Recognizer()
    mic = sr.Microphone()

    global authenticated
    play_tts("Say Jarvis to begin.")

    while True:
        with mic as source:
            recognizer.adjust_for_ambient_noise(source)
            print("🎤 Listening...")
            audio = recognizer.listen(source)

        try:
            command = recognizer.recognize_google(audio).lower()
            print(f"✅ Heard: {command}")

            if "jarvis" in command:
                if not authenticated:
                    play_tts("Please say the password.")
                    authenticate_user()
                    continue

                # Handle commands
                if "open" in command:
                    open_app(command.split("open")[-1].strip())
                elif "close" in command:
                    close_app(command.split("close")[-1].strip())
                elif "set volume" in command:
                    set_volume(command)
                elif "exit" in command or "quit" in command:
                    play_tts("Goodbye master.")
                    break
                else:
                    # Route to DialoGPT for unknown commands
                    user_query = command.replace("jarvis", "").strip()
                    if user_query:
                        print("🤖 Sending to DialoGPT...")
                        reply = ask_dialoGPT(user_query)
                        print(f"🤖 Jarvis: {reply}")
                        play_tts(reply)

        except sr.UnknownValueError:
            print("⚠️ Could not understand.")
        except sr.RequestError as e:
            print(f"❌ SR error: {e}")

def main():
    start_listening()

if __name__ == "__main__":
    main()
