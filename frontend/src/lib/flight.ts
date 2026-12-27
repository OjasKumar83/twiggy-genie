import { gsap, MOTION_OK } from './motion';

const visible = (element: Element) => element.getClientRects().length > 0;

/**
 * Sends a small copy of the dish's picture in an arc from where it was added to wherever the cart is now.
 * Anything marked data-cart-target can receive it; a group order has its own target.
 */
export function flyToCart(from: Element | null | undefined, into = '[data-cart-target]') {
  if (!from || !window.matchMedia(MOTION_OK).matches) return;
  const card = from.closest<HTMLElement>('[data-dish]');
  // A card whose picture is elsewhere on the page says where, with data-picture.
  const picture = card?.dataset.picture ? document.querySelector<HTMLImageElement>(card.dataset.picture) : card?.querySelector('img');
  if (!picture) return;
  const start = picture.getBoundingClientRect();
  if (!start.width) return;
  const target = [...document.querySelectorAll(into)].find(visible);
  const end = target?.getBoundingClientRect() ?? new DOMRect(innerWidth / 2 - 20, innerHeight - 130, 40, 40);

  const size = Math.min(start.width, start.height, 180);
  const plate = document.createElement('div');
  plate.setAttribute('aria-hidden', 'true');
  plate.style.cssText = `position:fixed;z-index:90;left:0;top:0;width:${size}px;height:${size}px;border-radius:50%;overflow:hidden;pointer-events:none;box-shadow:0 18px 40px -12px rgb(0 0 0 / .45)`;
  const copy = picture.cloneNode() as HTMLImageElement;
  copy.removeAttribute('class');
  copy.style.cssText = 'width:100%;height:100%;object-fit:cover';
  plate.append(copy);
  document.body.append(plate);

  const x = start.left + (start.width - size) / 2;
  const y = start.top + (start.height - size) / 2;
  const toX = end.left + end.width / 2 - size / 2;
  const toY = end.top + end.height / 2 - size / 2;
  // Up first when the cart is above, a hop when it is below.
  gsap
    .timeline({ onComplete: () => plate.remove() })
    .set(plate, { x, y })
    .to(plate, { x: toX, duration: 0.7, ease: 'power2.in' }, 0)
    .to(plate, { y: toY, duration: 0.7, ease: toY > y ? 'back.in(1.3)' : 'power2.out' }, 0)
    .to(plate, { scale: 28 / size, rotation: 220, duration: 0.7, ease: 'power2.in' }, 0)
    .to(plate, { opacity: 0, duration: 0.12 }, 0.62)
    .fromTo(target ?? {}, { scale: 1.1 }, { scale: 1, duration: 0.6, ease: 'elastic.out(1.1, 0.5)', clearProps: 'scale,transform' }, 0.66);
}
