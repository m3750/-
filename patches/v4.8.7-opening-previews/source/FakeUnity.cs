namespace UnityEngine.InputSystem {
    public class ButtonControl { public bool wasPressedThisFrame {get;set;} }
    public class AnyKeyControl: ButtonControl {}
    public class Keyboard {
        public static Keyboard current {get;set;}
        public AnyKeyControl anyKey {get;set;}
    }
}
