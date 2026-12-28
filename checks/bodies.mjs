// The bodies every check runs on: an average woman, a tall strong man, a small heavy older woman, and a drawn figure with a big head and long legs.
export const BODIES = {
  woman: { sex: 0, age: 26, muscle: .5, weight: .45, height_cm: 168 },
  tall: { sex: 1, age: 30, muscle: .85, weight: .5, height_cm: 196, lengths: { thigh: 1.06, shin: 1.08, upper_arm: 1.04, forearm: 1.06 } },
  heavy: { sex: .1, age: 62, muscle: .35, weight: .92, height_cm: 152, lengths: { thigh: .94, shin: .94 } },
  drawn: { sex: .1, age: 25, muscle: .4, weight: .3, height_cm: 160, sizes: { head: 1.45, hand: 1.1 }, eyes: { size: 1.45 }, lengths: { thigh: 1.1, shin: 1.12, neck: .9 } },
};
