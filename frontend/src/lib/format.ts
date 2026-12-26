const rupeeFormat = new Intl.NumberFormat('en-IN', {
  style: 'currency',
  currency: 'INR',
  maximumFractionDigits: 0,
});
const clockFormat = new Intl.DateTimeFormat('en-IN', {
  timeZone: 'Asia/Kolkata',
  hour: 'numeric',
  minute: '2-digit',
});
const dayFormat = new Intl.DateTimeFormat('en-IN', {
  timeZone: 'Asia/Kolkata',
  day: 'numeric',
  month: 'short',
});

export const rupees = (amount: number) => rupeeFormat.format(amount);
export const clockTime = (date: Date) => clockFormat.format(date);
export const dayAndTime = (iso: string) => {
  const date = new Date(iso);
  return `${dayFormat.format(date)}, ${clockFormat.format(date)}`;
};
export const plural = (count: number, one: string, many = `${one}s`) =>
  `${count} ${count === 1 ? one : many}`;
export const firstName = (name: string) => name.trim().split(/\s+/)[0] ?? name;
