using System;
using System.Reflection;

// Optional backend. The game's UI can be hosted by builds using either Unity
// input backend. Resolve optional types once so legacy builds have no dependency.
public static class ModernKeyboard {
    static bool resolved;
    static PropertyInfo current, anyKey, pressed;
    public static bool Pressed() {
        try {
            if (!resolved) {
                resolved = true;
                var keyboard = Type.GetType("UnityEngine.InputSystem.Keyboard, Unity.InputSystem", false);
                if (keyboard != null) {
                    current = keyboard.GetProperty("current", BindingFlags.Public | BindingFlags.Static | BindingFlags.DeclaredOnly);
                    anyKey = keyboard.GetProperty("anyKey");
                    if (anyKey != null) pressed = anyKey.PropertyType.GetProperty("wasPressedThisFrame");
                }
            }
            if (current == null || anyKey == null || pressed == null) return false;
            var board = current.GetValue(null, null);
            if (board == null) return false;
            var control = anyKey.GetValue(board, null);
            return control != null && (bool)pressed.GetValue(control, null);
        } catch (Exception) {
            return false;
        }
    }
}
