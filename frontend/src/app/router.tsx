import type { ComponentType } from 'react';
import { createBrowserRouter, Outlet, type RouteObject, ScrollRestoration } from 'react-router';
import { HomePage } from '../features/home/HomePage';
import { APP_PATH } from '../lib/config';
import { PATHS } from '../lib/paths';
import { AppShell } from './AppShell';
import { NotFound, RouteError } from './RouteError';
import { RequireUser, SignedOutOnly, Splash } from './guards';

function Root() {
  return (
    <>
      <ScrollRestoration />
      <Outlet />
    </>
  );
}

/** Each screen is its own small file, fetched when it is first opened. Home comes with the app. */
const page =
  <Name extends string>(load: () => Promise<Record<Name, ComponentType>>, name: Name) =>
  async () => ({ Component: (await load())[name] });

const pages: RouteObject[] = [
  {
    element: <Root />,
    errorElement: <RouteError />,
    hydrateFallbackElement: <Splash />,
    children: [
      {
        element: <SignedOutOnly />,
        children: [
          { path: PATHS.welcome, lazy: page(() => import('../features/auth/WelcomePage'), 'WelcomePage') },
          { path: PATHS.login, lazy: page(() => import('../features/auth/LoginPage'), 'LoginPage') },
          { path: PATHS.signup, lazy: page(() => import('../features/auth/SignupPage'), 'SignupPage') },
        ],
      },
      {
        element: <RequireUser />,
        children: [
          {
            element: <AppShell />,
            children: [
              { path: PATHS.home, element: <HomePage /> },
              { path: PATHS.search, lazy: page(() => import('../features/home/SearchPage'), 'SearchPage') },
              { path: PATHS.restaurant, lazy: page(() => import('../features/restaurant/RestaurantPage'), 'RestaurantPage') },
              { path: PATHS.genie, lazy: page(() => import('../features/chat/ChatPage'), 'ChatPage') },
              { path: PATHS.orders, lazy: page(() => import('../features/orders/OrdersPage'), 'OrdersPage') },
              { path: PATHS.order, lazy: page(() => import('../features/orders/OrderPage'), 'OrderPage') },
              { path: PATHS.group, lazy: page(() => import('../features/groups/GroupPage'), 'GroupPage') },
              { path: PATHS.profile, lazy: page(() => import('../features/profile/ProfilePage'), 'ProfilePage') },
              { path: PATHS.credits, lazy: page(() => import('../features/credits/CreditsPage'), 'CreditsPage') },
              { path: '*', element: <NotFound /> },
            ],
          },
        ],
      },
    ],
  },
];

export const router = createBrowserRouter(pages, { basename: APP_PATH });
