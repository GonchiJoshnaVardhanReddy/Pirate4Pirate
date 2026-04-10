export const backdropVariants = {
  hidden: { opacity: 0 },
  visible: { opacity: 1 }
};

export const modalVariants = {
  hidden: { opacity: 0, scale: 0.95, y: 16 },
  visible: {
    opacity: 1,
    scale: 1,
    y: 0,
    transition: { type: "spring", stiffness: 220, damping: 22 }
  },
  exit: { opacity: 0, scale: 0.96, y: 14, transition: { duration: 0.2 } }
};
