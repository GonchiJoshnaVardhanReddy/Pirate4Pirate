export const pageVariants = {
  initial: { opacity: 0, y: 22, scale: 0.985, filter: "blur(2px)" },
  enter: { opacity: 1, y: 0, scale: 1, filter: "blur(0px)" },
  exit: { opacity: 0, y: -16, scale: 0.99, filter: "blur(2px)" }
};

export const pageTransition = {
  duration: 0.4,
  ease: [0.25, 0.1, 0.25, 1]
};
