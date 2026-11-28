import sys
import time
import os
import threading

class BaseKeyboard:
    def type_char(self, char: str):
        raise NotImplementedError

    def type_backspace(self):
        raise NotImplementedError

    def check_failsafe(self) -> bool:
        return False


class X11Keyboard(BaseKeyboard):
    """Native X11 virtual keyboard using libX11 and libXtst with strict 64-bit typing."""

    def __init__(self):
        import ctypes
        from ctypes import c_void_p, c_ulong, c_ubyte, c_uint, c_int, c_char_p, POINTER, byref

        self.ctypes = ctypes
        self.byref = byref
        self.c_ulong = c_ulong
        self.c_int = c_int
        self.c_uint = c_uint
        self._lock = threading.Lock()

        self.x11 = ctypes.cdll.LoadLibrary("libX11.so.6")
        self.xtst = ctypes.cdll.LoadLibrary("libXtst.so.6")

        # Initialize multi-threading support in Xlib
        self.x11.XInitThreads.restype = c_int
        self.x11.XInitThreads.argtypes = []
        try:
            self.x11.XInitThreads()
        except Exception:
            pass

        # Strict function signatures for 64-bit safety
        self.x11.XOpenDisplay.restype = c_void_p
        self.x11.XOpenDisplay.argtypes = [c_char_p]

        self.x11.XCloseDisplay.restype = c_int
        self.x11.XCloseDisplay.argtypes = [c_void_p]

        self.x11.XFlush.restype = c_int
        self.x11.XFlush.argtypes = [c_void_p]

        self.x11.XStringToKeysym.restype = c_ulong
        self.x11.XStringToKeysym.argtypes = [c_char_p]

        self.x11.XKeysymToKeycode.restype = c_ubyte
        self.x11.XKeysymToKeycode.argtypes = [c_void_p, c_ulong]

        self.x11.XDefaultRootWindow.restype = c_ulong
        self.x11.XDefaultRootWindow.argtypes = [c_void_p]

        # XQueryPointer must have exact 64-bit pointers to prevent SIGSEGV
        self.x11.XQueryPointer.restype = c_int
        self.x11.XQueryPointer.argtypes = [
            c_void_p,          # Display*
            c_ulong,           # Window
            POINTER(c_ulong),  # root_return
            POINTER(c_ulong),  # child_return
            POINTER(c_int),    # root_x_return
            POINTER(c_int),    # root_y_return
            POINTER(c_int),    # win_x_return
            POINTER(c_int),    # win_y_return
            POINTER(c_uint)    # mask_return
        ]

        self.xtst.XTestFakeKeyEvent.restype = c_int
        self.xtst.XTestFakeKeyEvent.argtypes = [
            c_void_p,  # Display*
            c_uint,    # keycode
            c_int,     # is_press (True=1, False=0)
            c_ulong    # delay
        ]

        self.display = self.x11.XOpenDisplay(None)
        if not self.display:
            raise RuntimeError("Cannot open X11 Display. Ensure DISPLAY environment variable is set.")

        self.root_window = self.x11.XDefaultRootWindow(self.display)
        self._init_keymap()

    def _init_keymap(self):
        """Map common characters to (needs_shift, keycode)"""
        self.shift_keycode = self._get_keycode(b"Shift_L")
        self.backspace_keycode = self._get_keycode(b"BackSpace")
        self.return_keycode = self._get_keycode(b"Return")
        self.tab_keycode = self._get_keycode(b"Tab")
        self.space_keycode = self._get_keycode(b"space")

        self.char_map = {}

        # Lowercase letters & uppercase
        for c in range(ord('a'), ord('z') + 1):
            ch = chr(c)
            kc = self._get_keycode(ch.encode('ascii'))
            self.char_map[ch] = (False, kc)
            self.char_map[ch.upper()] = (True, kc)

        # Numbers and shifted symbols
        num_symbols = {
            '0': (')', b"0"),
            '1': ('!', b"1"),
            '2': ('@', b"2"),
            '3': ('#', b"3"),
            '4': ('$', b"4"),
            '5': ('%', b"5"),
            '6': ('^', b"6"),
            '7': ('&', b"7"),
            '8': ('*', b"8"),
            '9': ('(', b"9"),
        }
        for num, (sym, sym_name) in num_symbols.items():
            kc = self._get_keycode(sym_name)
            self.char_map[num] = (False, kc)
            self.char_map[sym] = (True, kc)

        # Punctuations
        punct_map = [
            ('.', '>', b"period"),
            (',', '<', b"comma"),
            (';', ':', b"semicolon"),
            ("'", '"', b"apostrophe"),
            ('/', '?', b"slash"),
            ('\\', '|', b"backslash"),
            ('-', '_', b"minus"),
            ('=', '+', b"equal"),
            ('[', '{', b"bracketleft"),
            (']', '}', b"bracketright"),
            ('`', '~', b"grave"),
        ]
        for unshifted, shifted, name in punct_map:
            kc = self._get_keycode(name)
            self.char_map[unshifted] = (False, kc)
            self.char_map[shifted] = (True, kc)

        self.char_map[' '] = (False, self.space_keycode)
        self.char_map['\t'] = (False, self.tab_keycode)
        self.char_map['\n'] = (False, self.return_keycode)
        self.char_map['\r'] = (False, self.return_keycode)

    def _get_keycode(self, name_bytes: bytes) -> int:
        sym = self.x11.XStringToKeysym(name_bytes)
        return self.x11.XKeysymToKeycode(self.display, sym)

    def _key_event(self, keycode: int, is_press: bool):
        with self._lock:
            if not self.display:
                return
            self.xtst.XTestFakeKeyEvent(self.display, keycode, 1 if is_press else 0, 0)
            self.x11.XFlush(self.display)

    def type_char(self, char: str):
        # Normalize unicode variants
        if char in ('\u201c', '\u201d'):
            char = '"'
        elif char in ('\u2018', '\u2019'):
            char = "'"
        elif char in ('\u2014', '\u2013'):
            char = '-'
        elif char == '\u2026':
            for _ in range(3):
                self.type_char('.')
            return
        elif char == '\u00a0':
            char = ' '

        if char not in self.char_map:
            if char.lower() in self.char_map:
                char = char.lower()
            else:
                return

        needs_shift, keycode = self.char_map[char]
        if keycode == 0:
            return

        if needs_shift:
            self._key_event(self.shift_keycode, True)
            time.sleep(0.012)

        self._key_event(keycode, True)
        time.sleep(0.018)
        self._key_event(keycode, False)

        if needs_shift:
            time.sleep(0.012)
            self._key_event(self.shift_keycode, False)

    def type_backspace(self):
        self._key_event(self.backspace_keycode, True)
        time.sleep(0.02)
        self._key_event(self.backspace_keycode, False)

    def check_failsafe(self) -> bool:
        """Safely check if mouse pointer is in top-left corner (0,0) or (<= 5, <= 5) for emergency stop."""
        try:
            with self._lock:
                if not self.display:
                    return False

                root_ret = self.c_ulong()
                child_ret = self.c_ulong()
                root_x = self.c_int()
                root_y = self.c_int()
                win_x = self.c_int()
                win_y = self.c_int()
                mask = self.c_uint()

                res = self.x11.XQueryPointer(
                    self.display, self.root_window,
                    self.byref(root_ret), self.byref(child_ret),
                    self.byref(root_x), self.byref(root_y),
                    self.byref(win_x), self.byref(win_y),
                    self.byref(mask)
                )

                if res:
                    return root_x.value <= 5 and root_y.value <= 5
                return False
        except Exception:
            return False

    def close(self):
        with self._lock:
            if self.display:
                try:
                    self.x11.XCloseDisplay(self.display)
                except Exception:
                    pass
                self.display = None


class WindowsKeyboard(BaseKeyboard):
    """Native Windows virtual keyboard using user32 SendInput (zero external dependencies)."""

    def __init__(self):
        import ctypes
        from ctypes import Structure, Union, c_ulong, c_ushort, c_short, c_long, byref, sizeof, POINTER

        self.ctypes = ctypes
        self.user32 = ctypes.windll.user32

        class KEYBDINPUT(Structure):
            _fields_ = [
                ("wVk", c_ushort),
                ("wScan", c_ushort),
                ("dwFlags", c_ulong),
                ("time", c_ulong),
                ("dwExtraInfo", POINTER(c_ulong))
            ]

        class HARDWAREINPUT(Structure):
            _fields_ = [
                ("uMsg", c_ulong),
                ("wParamL", c_ushort),
                ("wParamH", c_ushort)
            ]

        class MOUSEINPUT(Structure):
            _fields_ = [
                ("dx", c_long),
                ("dy", c_long),
                ("mouseData", c_ulong),
                ("dwFlags", c_ulong),
                ("time", c_ulong),
                ("dwExtraInfo", POINTER(c_ulong))
            ]

        class INPUT_I(Union):
            _fields_ = [
                ("ki", KEYBDINPUT),
                ("mi", MOUSEINPUT),
                ("hi", HARDWAREINPUT)
            ]

        class INPUT(Structure):
            _fields_ = [
                ("type", c_ulong),
                ("ii", INPUT_I)
            ]

        class POINT(Structure):
            _fields_ = [
                ("x", c_long),
                ("y", c_long)
            ]

        self.INPUT = INPUT
        self.POINT = POINT
        self.INPUT_KEYBOARD = 1
        self.KEYEVENTF_KEYUP = 0x0002
        self.KEYEVENTF_UNICODE = 0x0004
        self.VK_BACK = 0x08
        self.VK_RETURN = 0x0D
        self.VK_TAB = 0x09

    def _send_input(self, inp):
        self.user32.SendInput(1, self.ctypes.byref(inp), self.ctypes.sizeof(inp))

    def _send_vk(self, vk_code: int):
        down = self.INPUT(type=self.INPUT_KEYBOARD)
        down.ii.ki.wVk = vk_code
        down.ii.ki.wScan = 0
        down.ii.ki.dwFlags = 0
        self._send_input(down)
        time.sleep(0.015)

        up = self.INPUT(type=self.INPUT_KEYBOARD)
        up.ii.ki.wVk = vk_code
        up.ii.ki.wScan = 0
        up.ii.ki.dwFlags = self.KEYEVENTF_KEYUP
        self._send_input(up)

    def type_char(self, char: str):
        # Normalize unicode variants
        if char in ('\u201c', '\u201d'):
            char = '"'
        elif char in ('\u2018', '\u2019'):
            char = "'"
        elif char in ('\u2014', '\u2013'):
            char = '-'
        elif char == '\u2026':
            for _ in range(3):
                self.type_char('.')
            return
        elif char == '\u00a0':
            char = ' '

        if char in ('\n', '\r'):
            self._send_vk(self.VK_RETURN)
            return
        elif char == '\t':
            self._send_vk(self.VK_TAB)
            return

        scan = ord(char)
        down = self.INPUT(type=self.INPUT_KEYBOARD)
        down.ii.ki.wVk = 0
        down.ii.ki.wScan = scan
        down.ii.ki.dwFlags = self.KEYEVENTF_UNICODE
        self._send_input(down)
        time.sleep(0.015)

        up = self.INPUT(type=self.INPUT_KEYBOARD)
        up.ii.ki.wVk = 0
        up.ii.ki.wScan = scan
        up.ii.ki.dwFlags = self.KEYEVENTF_UNICODE | self.KEYEVENTF_KEYUP
        self._send_input(up)

    def type_backspace(self):
        self._send_vk(self.VK_BACK)

    def check_failsafe(self) -> bool:
        try:
            pt = self.POINT()
            if self.user32.GetCursorPos(self.ctypes.byref(pt)):
                return pt.x <= 5 and pt.y <= 5
            return False
        except Exception:
            return False


class MacOSKeyboard(BaseKeyboard):
    """macOS virtual keyboard using pynput with Accessibility guidance."""

    def __init__(self):
        try:
            from pynput.keyboard import Controller, Key
            import pynput.mouse
            self._controller = Controller()
            self._mouse = pynput.mouse.Controller()
            self._key = Key
        except ImportError:
            raise RuntimeError(
                "On macOS, please install pynput: pip3 install pynput\n"
                "Also make sure your Terminal/IDE has Accessibility permissions in:\n"
                "System Settings -> Privacy & Security -> Accessibility"
            )

    def type_char(self, char: str):
        if char in ('\u201c', '\u201d'):
            char = '"'
        elif char in ('\u2018', '\u2019'):
            char = "'"
        elif char in ('\u2014', '\u2013'):
            char = '-'
        elif char == '\u2026':
            for _ in range(3):
                self.type_char('.')
            return
        elif char == '\u00a0':
            char = ' '

        if char == '\n':
            self._controller.tap(self._key.enter)
        elif char == '\t':
            self._controller.tap(self._key.tab)
        else:
            self._controller.type(char)

    def type_backspace(self):
        self._controller.tap(self._key.backspace)

    def check_failsafe(self) -> bool:
        try:
            x, y = self._mouse.position
            return x <= 5 and y <= 5
        except Exception:
            return False


class FallbackKeyboard(BaseKeyboard):
    """Fallback keyboard using pynput or pyautogui if available."""
    def __init__(self):
        try:
            from pynput.keyboard import Controller, Key
            self._controller = Controller()
            self._key = Key
            self._type = "pynput"
        except ImportError:
            try:
                import pyautogui
                self._pyautogui = pyautogui
                self._type = "pyautogui"
            except ImportError:
                raise RuntimeError("No compatible keyboard backend found. Please install pynput: pip install pynput")

    def type_char(self, char: str):
        if self._type == "pynput":
            if char == '\n':
                self._controller.tap(self._key.enter)
            elif char == '\t':
                self._controller.tap(self._key.tab)
            else:
                self._controller.type(char)
        else:
            self._pyautogui.write(char)

    def type_backspace(self):
        if self._type == "pynput":
            self._controller.tap(self._key.backspace)
        else:
            self._pyautogui.press('backspace')


def get_keyboard_backend() -> BaseKeyboard:
    """Return the most appropriate keyboard backend for the current platform."""
    platform = sys.platform

    if platform == "win32":
        try:
            return WindowsKeyboard()
        except Exception as e:
            print(f"[Keyboard] Native Windows backend failed: {e}. Trying fallback...")

    elif platform == "darwin":
        try:
            return MacOSKeyboard()
        except Exception as e:
            print(f"[Keyboard] macOS backend failed: {e}. Trying fallback...")

    elif platform.startswith("linux"):
        if os.environ.get("DISPLAY"):
            try:
                return X11Keyboard()
            except Exception as e:
                print(f"[Keyboard] Native X11 failed: {e}. Trying fallback...")

    return FallbackKeyboard()
