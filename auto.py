import time
import threading

import pyautogui
from pynput import keyboard

# ===== PyAutoGUI settings =====
pyautogui.PAUSE = 0          # no delay between actions
pyautogui.FAILSAFE = True    # move mouse to top-left corner to trigger failsafe


# ===== Cycle timing settings =====
HOLD_SECONDS = 2.25    # how long to hold the mouse button down
RELEASE_SECONDS = 1.7 # how long to release between holds


# ===== State flags =====
held = False          # continuous hold mode
cycle = False         # cycle mode
auto = False          # fast autoclick mode

stop_cycle_event = threading.Event()
cycle_thread = None

stop_auto_event = threading.Event()
auto_thread = None


# ===== Worker threads =====

def cycle_worker():
    """
    Cycle mode:
    Hold left click for HOLD_SECONDS,
    release for RELEASE_SECONDS,
    repeat until stop_cycle_event is set.
    """
    global cycle
    while not stop_cycle_event.is_set():
        # Hold down
        print(f"[Cycle] Holding left click for {HOLD_SECONDS} seconds...")
        pyautogui.mouseDown()
        start = time.time()
        while time.time() - start < HOLD_SECONDS:
            if stop_cycle_event.is_set():
                break
            time.sleep(0.1)

        # Always release before switching to "up" phase
        pyautogui.mouseUp()

        if stop_cycle_event.is_set():
            break

        # Release
        print(f"[Cycle] Releasing for {RELEASE_SECONDS} seconds...")
        start = time.time()
        while time.time() - start < RELEASE_SECONDS:
            if stop_cycle_event.is_set():
                break
            time.sleep(0.1)

    # Safety: ensure mouse is up when cycle stops
    pyautogui.mouseUp()
    cycle = False
    print("[Cycle] Cycle mode stopped.")


def start_cycle():
    global cycle, cycle_thread
    if cycle:
        return
    print("[Cycle] Cycle mode ON.")
    cycle = True
    stop_cycle_event.clear()
    cycle_thread = threading.Thread(target=cycle_worker, daemon=True)
    cycle_thread.start()


def stop_cycle():
    global cycle
    if not cycle:
        return
    print("[Cycle] Stopping cycle mode...")
    stop_cycle_event.set()
    cycle = False


def auto_worker():
    """
    Fast autoclicker:
    Left-click as fast as possible until stop_auto_event is set.
    """
    global auto
    print("[Auto] Fast autoclicker ON.")
    while not stop_auto_event.is_set():
        pyautogui.click()
        # effectively "as fast as possible"
        time.sleep(0)
    auto = False
    print("[Auto] Fast autoclicker OFF.")


def start_auto():
    global auto, auto_thread
    if auto:
        return
    stop_auto_event.clear()
    auto = True
    auto_thread = threading.Thread(target=auto_worker, daemon=True)
    auto_thread.start()


def stop_auto():
    global auto
    if not auto:
        return
    print("[Auto] Stopping fast autoclicker...")
    stop_auto_event.set()
    auto = False


# ===== Shared helpers =====

def stop_all_modes():
    """Turn off all modes and release mouse."""
    global held
    if held:
        pyautogui.mouseUp()
        held = False
        print("[Hold] Continuous hold OFF.")

    if cycle:
        stop_cycle()

    if auto:
        stop_auto()

    # Extra safety
    pyautogui.mouseUp()


# ===== Key handling =====

def on_press(key):
    global held
    try:
        # F1 - toggle fast autoclicker
        if key == keyboard.Key.f1:
            if auto:
                # If already on, turn it off
                stop_auto()
            else:
                # Turn off other modes, then start auto
                stop_all_modes()
                start_auto()

        # F2 - toggle continuous hold
        elif key == keyboard.Key.f2:
            if held:
                # Already holding, so release
                pyautogui.mouseUp()
                held = False
                print("[Hold] Continuous hold OFF.")
            else:
                # Turn off other modes, then start hold
                stop_all_modes()
                pyautogui.mouseDown()
                held = True
                print("[Hold] Continuous hold ON.")

        # F3 - toggle cycle mode
        elif key == keyboard.Key.f3:
            if cycle:
                # Already cycling, so stop
                stop_cycle()
            else:
                # Turn off other modes, then start cycle
                stop_all_modes()
                start_cycle()

        # Esc - clean exit
        elif key == keyboard.Key.esc:
            print("[Exit] Exiting script...")
            stop_all_modes()
            return False  # stop listener

    except Exception as e:
        print("Error:", e)


print("Controls:")
print("  F1  - LMB Autoclicker")
print("  F2  - Toggle mouseDown Hold")
print("  F3  - Toggle cycle ")
print("  ESC - Quit")

# Start listening for key presses
with keyboard.Listener(on_press=on_press) as listener:
    listener.join()
