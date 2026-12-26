const indiaDay = new Intl.DateTimeFormat('en-CA', {
  timeZone: 'Asia/Kolkata',
  year: 'numeric',
  month: '2-digit',
  day: '2-digit',
});

/** Today in India as "MM-DD", wherever the visitor is. */
export const monthDayInIndia = (now: Date = new Date()) => indiaDay.format(now).slice(5);
export const yearInIndia = (now: Date = new Date()) => Number(indiaDay.format(now).slice(0, 4));
