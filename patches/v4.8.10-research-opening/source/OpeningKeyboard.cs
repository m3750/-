using System;
using System.Runtime.InteropServices;

namespace SeaPower.UnitUnlock {
    internal sealed class OpeningKeyboard {
        readonly byte[] previous = new byte[256];
        readonly byte[] current = new byte[256];
        bool sampled;

        [DllImport("user32.dll")] static extern IntPtr GetForegroundWindow();
        [DllImport("user32.dll")] static extern uint GetWindowThreadProcessId(IntPtr window, out uint process);
        [DllImport("kernel32.dll")] static extern uint GetCurrentProcessId();
        [DllImport("user32.dll")] static extern bool GetKeyboardState([Out] byte[] keys);

        // The calling UI thread's keyboard state. Only read while our game owns the foreground.
        internal bool Poll() {
            if (Environment.OSVersion.Platform != PlatformID.Win32NT) return false;
            uint owner;
            GetWindowThreadProcessId(GetForegroundWindow(), out owner);
            if (owner != GetCurrentProcessId() || !GetKeyboardState(current)) {
                sampled = false;
                return false;
            }
            bool fresh = Advance(previous, current, sampled);
            sampled = true;
            return fresh;
        }

        internal static bool Advance(byte[] previous, byte[] current, bool sampled) {
            bool fresh = false;
            // VK 1..6 are mouse buttons. Ignore toggle bits and keys held during entry.
            for (int i = 8; i < 255; i++) {
                if (sampled && (current[i] & 128) != 0 && (previous[i] & 128) == 0) fresh = true;
                previous[i] = current[i];
            }
            return fresh;
        }
    }
}
