export const cardHover = {
  rest: { y: 0, scale: 1 },
  hover: {
    y: -6,
    scale: 1.015,
    transition: { duration: 0.23, ease: "easeOut" }
  }
};

export const slideInCard = {
  hidden: { opacity: 0, x: 30, scale: 0.98 },
  visible: (index: number) => ({
    opacity: 1,
    x: 0,
    scale: 1,
    transition: {
      delay: index * 0.07,
      duration: 0.38,
      ease: "easeOut"
    }
  })
};
