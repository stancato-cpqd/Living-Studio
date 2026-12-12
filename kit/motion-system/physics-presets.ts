export const physicsPresets = {
  "gentle": {
    "stiffness": 120,
    "damping": 22,
    "mass": 1
  },
  "playful": {
    "stiffness": 180,
    "damping": 15,
    "mass": 0.8
  },
  "weighted": {
    "stiffness": 90,
    "damping": 24,
    "mass": 1.4
  }
} as const;
export const easing = {"enter": [0.22, 1, 0.36, 1], "exit": [0.4, 0, 1, 1], "transport": [0.3, 0.1, 0.2, 1]} as const;
