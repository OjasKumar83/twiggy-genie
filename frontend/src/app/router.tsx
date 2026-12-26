import { createBrowserRouter, Outlet, type RouteObject, ScrollRestoration } from 'react-router';
import { LoginPage } from '../features/auth/LoginPage';
import { SignupPage } from '../features/auth/SignupPage';
import { WelcomePage } from '../features/auth/WelcomePage';
import { ChatPage } from '../features/chat/ChatPage';
import { CreditsPage } from '../features/credits/CreditsPage';
import { HomePage } from '../features/home/HomePage';
import { SearchPage } from '../features/home/SearchPage';
import { OrderPage } from '../features/orders/OrderPage';
import { OrdersPage } from '../features/orders/OrdersPage';
import { ProfilePage } from '../features/profile/ProfilePage';
import { RestaurantPage } from '../features/restaurant/RestaurantPage';
import { APP_PATH } from '../lib/config';
import { PATHS } from '../lib/paths';
import { AppShell } from './AppShell';
import { NotFound, RouteError } from './RouteError';
import { RequireUser, SignedOutOnly } from './guards';

function Root() {
  return (
    <>
      <ScrollRestoration />
      <Outlet />
    </>
  );
}

const pages: RouteObject[] = [
  {
    element: <Root />,
    errorElement: <RouteError />,
    children: [
      {
        element: <SignedOutOnly />,
        children: [
          { path: PATHS.welcome, element: <WelcomePage /> },
          { path: PATHS.login, element: <LoginPage /> },
          { path: PATHS.signup, element: <SignupPage /> },
        ],
      },
      {
        element: <RequireUser />,
        children: [
          {
            element: <AppShell />,
            children: [
              { path: PATHS.home, element: <HomePage /> },
              { path: PATHS.search, element: <SearchPage /> },
              { path: PATHS.restaurant, element: <RestaurantPage /> },
              { path: PATHS.genie, element: <ChatPage /> },
              { path: PATHS.orders, element: <OrdersPage /> },
              { path: PATHS.order, element: <OrderPage /> },
              { path: PATHS.profile, element: <ProfilePage /> },
              { path: PATHS.credits, element: <CreditsPage /> },
              { path: '*', element: <NotFound /> },
            ],
          },
        ],
      },
    ],
  },
];

export const router = createBrowserRouter(pages, { basename: APP_PATH });
