import os
import json
import ssl
import getpass
import urllib.request
import urllib.error

# =================================
# ARNOB AI 2.0 (Groq, free) - iSH
# =================================

API_URL = "https://api.groq.com/openai/v1/chat/completions"
MODEL = "openai/gpt-oss-120b"
HOME = os.path.expanduser("~")
HISTORY_FILE = os.path.join(HOME, "history.json")
KEY_FILE = os.path.join(HOME, ".groqkey")
MAX_HISTORY = 30

# Keep False in iSH (uses ca-certificates). Set True only
# if you get CERTIFICATE_VERIFY_FAILED. Less safe.
INSECURE_SSL = False

RESET = "\033[0m"
CYAN = "\033[96m"
GREEN = "\033[92m"
BLUE = "\033[94m"
RED = "\033[91m"
YELLOW = "\033[93m"
WHITE = "\033[97m"


def make_ssl_context():
    if INSECURE_SSL:
        return ssl._create_unverified_context()
    return ssl.create_default_context()


SSL_CTX = make_ssl_context()


def banner():
    os.system("clear")
    w = 36
    print(CYAN + "╔" + "═" * w + "╗")
    for t in ["", "ARNOB AI", "ONLINE CHATBOT", "", "VERSION 2.0"]:
        print("║" + t.center(w) + "║")
    print("╚" + "═" * w + "╝" + RESET)


def load_key():
    try:
        with open(KEY_FILE, "r") as f:
            return f.read().strip()
    except OSError:
        return ""


def save_key(key):
    try:
        with open(KEY_FILE, "w") as f:
            f.write(key)
        try:
            os.chmod(KEY_FILE, 0o600)
        except OSError:
            pass
        return True
    except OSError:
        return False


def load_history():
    try:
        with open(HISTORY_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, list):
            return [
                item for item in data
                if isinstance(item, dict)
                and item.get("role") in ("user", "assistant")
                and isinstance(item.get("content"), str)
            ]
    except (OSError, ValueError):
        pass
    return []


def save_history(history):
    try:
        with open(HISTORY_FILE, "w", encoding="utf-8") as f:
            json.dump(history[-MAX_HISTORY:], f,
                      ensure_ascii=False, indent=2)
    except OSError as e:
        print(RED + "History save error: " + str(e) + RESET)


def show_help():
    print(YELLOW + """
AVAILABLE COMMANDS

/help        Show commands
/history     Show previous messages
/clear       Clear conversation
/forgetkey   Delete the saved API key
/exit        Exit ARNOB AI
""" + RESET)


def print_api_error(event):
    error = event.get("error", event)
    print(RED + "\n\nAI ERROR:" + RESET)
    if isinstance(error, dict):
        print(json.dumps(error, indent=2, ensure_ascii=False))
    else:
        print(str(error))


def ask_ai(api_key, history):
    messages = [{
        "role": "system",
        "content": (
            "You are ARNOB AI, a helpful assistant. "
            "Speak naturally. Support both Bangla and English. "
            "Give clear and useful answers."
        )
    }]
    messages += history[-MAX_HISTORY:]

    payload = {"model": MODEL, "messages": messages, "stream": True}

    request = urllib.request.Request(
        API_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": "Bearer " + api_key,
            "Content-Type": "application/json",
            "User-Agent": "arnob-ai/2.0"
        },
        method="POST"
    )

    answer = ""

    try:
        with urllib.request.urlopen(
            request, timeout=120, context=SSL_CTX
        ) as response:

            print(BLUE + "\nARNOB AI > " + RESET, end="", flush=True)

            for line in response:
                line = line.decode("utf-8").strip()

                if not line.startswith("data:"):
                    continue

                raw = line[5:].strip()
                if not raw:
                    continue
                if raw == "[DONE]":
                    break

                try:
                    event = json.loads(raw)
                except ValueError:
                    continue

                if "error" in event:
                    print_api_error(event)
                    return None

                for choice in event.get("choices", []):
                    piece = choice.get("delta", {}).get("content")
                    if piece:
                        print(piece, end="", flush=True)
                        answer += piece

            print("\n")
            return answer if answer else None

    except urllib.error.HTTPError as e:
        print(RED + "\nHTTP ERROR: " + str(e.code) + RESET)
        if e.code == 401:
            print("Your API key is wrong or was deleted.")
            print("Type /forgetkey, then restart and enter a new key.")
        elif e.code == 429:
            print("Rate limit reached. Wait a minute and try again.")
        try:
            print(e.read().decode("utf-8")[:1500])
        except Exception:
            pass

    except urllib.error.URLError as e:
        print(RED + "\nNETWORK ERROR:" + RESET)
        print(str(e.reason))
        if isinstance(e.reason, ssl.SSLError):
            print("Fix: run  apk add ca-certificates  or set")
            print("INSECURE_SSL = True at the top of ai.py (less safe).")

    except Exception as e:
        print(RED + "\nUNEXPECTED ERROR:" + RESET)
        print(str(e))

    return None


def main():
    banner()

    print(WHITE + "Welcome to ARNOB AI 2.0!")
    print("Free online AI (Groq)\n" + RESET)

    api_key = load_key()

    if not api_key:
        api_key = getpass.getpass("Enter your API key: ").strip()
        if not api_key:
            print(RED + "API key is required." + RESET)
            return
        ans = input("Save key on this phone? (y/n): ").strip().lower()
        if ans == "y":
            if save_key(api_key):
                print(GREEN + "Key saved." + RESET)
            else:
                print(RED + "Could not save key." + RESET)

    history = load_history()

    print(GREEN + "\nReady. Type /help for commands.")
    print("Type /exit to quit.\n" + RESET)

    while True:
        try:
            user = input(GREEN + "You > " + RESET).strip()

            if not user:
                continue

            if user == "/exit":
                print(CYAN + "\nGoodbye!" + RESET)
                break

            elif user == "/help":
                show_help()
                continue

            elif user == "/clear":
                history = []
                save_history(history)
                print(YELLOW + "Chat cleared!\n" + RESET)
                continue

            elif user == "/forgetkey":
                try:
                    os.remove(KEY_FILE)
                    print(YELLOW + "Saved key deleted.\n" + RESET)
                except OSError:
                    print(YELLOW + "No saved key found.\n" + RESET)
                continue

            elif user == "/history":
                print(CYAN + "\nCHAT HISTORY" + RESET)
                if not history:
                    print("No previous messages.")
                for item in history:
                    print(item["role"].upper() + ": " + item["content"])
                print()
                continue

            new_history = history + [{"role": "user", "content": user}]

            answer = ask_ai(api_key, new_history)

            if answer is not None:
                history = (new_history + [
                    {"role": "assistant", "content": answer}
                ])[-MAX_HISTORY:]
                save_history(history)
            else:
                print(YELLOW + "Message was not saved. "
                      "Check the error above.\n" + RESET)

        except (KeyboardInterrupt, EOFError):
            print(CYAN + "\nARNOB AI closed." + RESET)
            break


if __name__ == "__main__":
    main()
