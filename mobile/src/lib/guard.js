// A screen that must not be left by accident (the armed movement alarm) holds the phone's back button here.
let holder = null;

export function holdBack(fn) {
  holder = fn;
  return () => { if (holder === fn) holder = null; };
}

export const backHeld = () => (holder ? holder() !== false : false);
