import { lazy, Suspense } from "react";
import type React from "react";
import { createBrowserRouter, Navigate, Outlet, ScrollRestoration } from "react-router-dom";

import { AuthLayout } from "@/app/layout/AuthLayout";
import { Layout } from "@/app/layout/Layout";
import Register from "@/features/auth/pages/Register";
import { RequireSignIn } from "@/features/auth/RequireSignIn";
import { ResetComplete, ResetConfirm, ResetRequest, ResetSent } from "@/features/auth/pages/PasswordReset";
import SignIn from "@/features/auth/pages/SignIn";
import Verify from "@/features/auth/pages/Verify";
import Home from "@/features/site/Home";
import ModulePage from "@/features/site/ModulePage";
import NotFound from "@/features/site/NotFound";

// /analytics = the GIS workspace (GeoLibre). /geoportal (the Data Catalog page, features/geoportal) is hidden
// and redirects to Projects; its layers are in each project's Analyses tab.
const GisWorkspacePage = lazy(() => import("@/features/gis/GisWorkspacePage"));
const ProjectListPage = lazy(() => import("@/features/projects/ProjectListPage"));
const ProjectDetailPage = lazy(() => import("@/features/projects/ProjectDetailPage"));
const ProjectWizard = lazy(() => import("@/features/projects/ProjectWizard"));
const ImportPage = lazy(() => import("@/features/projects/ImportPage"));
const lazyEl = (el: React.ReactNode) => <Suspense fallback={null}>{el}</Suspense>;
/** Project pages: signed-in users only. */
const signedIn = (el: React.ReactNode) => <RequireSignIn>{lazyEl(el)}</RequireSignIn>;

function Root() {
  return (
    <>
      <ScrollRestoration />
      <Outlet />
    </>
  );
}

export const router = createBrowserRouter([
  {
    element: <Root />,
    children: [
      {
        element: <Layout />,
        children: [
          { path: "/", element: <Home /> },
          { path: "/projects/import", element: signedIn(<ImportPage />) },
          { path: "/:slug", element: <ModulePage /> },
          { path: "*", element: <NotFound /> },
        ],
      },
      {
        element: <Layout footer={false} />,
        children: [
          // The Data Catalog is hidden: its layers are in each project's Analyses tab.
          { path: "/geoportal", element: <Navigate to="/projects" replace /> },
          { path: "/analytics", element: <Suspense fallback={null}><GisWorkspacePage /></Suspense> },
          // Projects: list + map, onboarding wizard, project workspace (full height).
          { path: "/projects", element: signedIn(<ProjectListPage />) },
          { path: "/projects/review", element: signedIn(<ProjectListPage tab="review" />) },
          { path: "/projects/new", element: signedIn(<ProjectWizard />) },
          { path: "/projects/:code/edit", element: signedIn(<ProjectWizard />) },
          { path: "/projects/:code", element: signedIn(<ProjectDetailPage />) },
          // Old addresses
          { path: "/geo-portal", element: <Navigate to="/projects" replace /> },
          { path: "/geo-portal/classic", element: <Navigate to="/projects" replace /> },
        ],
      },
      {
        path: "/accounts",
        element: <AuthLayout />,
        children: [
          { path: "sign-in", element: <SignIn /> },
          { path: "register", element: <Register /> },
          { path: "verify", element: <Verify /> },
          { path: "password-reset", element: <ResetRequest /> },
          { path: "password-reset/sent", element: <ResetSent /> },
          { path: "password-reset/complete", element: <ResetComplete /> },
          { path: "password-reset/:uid/:token", element: <ResetConfirm /> },
        ],
      },
    ],
  },
]);
