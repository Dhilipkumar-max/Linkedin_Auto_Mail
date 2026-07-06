import React, { Suspense } from "react"
import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom"
import { QueryClient, QueryClientProvider } from "@tanstack/react-query"
import DashboardLayout from "./layouts/DashboardLayout"
import Login from "./pages/Login"

// Lazy loaded routes for performance
const Dashboard = React.lazy(() => import("./pages/Dashboard"))
const Internships = React.lazy(() => import("./pages/Internships"))
const Companies = React.lazy(() => import("./pages/Companies"))
const Recruiters = React.lazy(() => import("./pages/Recruiters"))
const Notifications = React.lazy(() => import("./pages/Notifications"))
const Scheduler = React.lazy(() => import("./pages/Scheduler"))
const Health = React.lazy(() => import("./pages/Health"))
const Logs = React.lazy(() => import("./pages/Logs"))
const Settings = React.lazy(() => import("./pages/Settings"))

// Initialize React Query Client
const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      retry: 1,
      refetchOnWindowFocus: false,
    },
  },
})

// Protected Route Wrapper
const ProtectedRoute = ({ children }: { children: React.ReactNode }) => {
  const role = localStorage.getItem("X-User-Role")
  if (!role) {
    return <Navigate to="/login" replace />
  }
  return <>{children}</>
}

function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <Routes>
          <Route path="/login" element={<Login />} />
          
          <Route path="/" element={<ProtectedRoute><DashboardLayout /></ProtectedRoute>}>
            <Route index element={<Navigate to="/dashboard" replace />} />
            
            <Route path="dashboard" element={
              <Suspense fallback={<div className="p-8 text-center">Loading Dashboard...</div>}>
                <Dashboard />
              </Suspense>
            } />
            
            <Route path="internships" element={
              <Suspense fallback={<div className="p-8 text-center">Loading Internships...</div>}>
                <Internships />
              </Suspense>
            } />
            
            <Route path="companies" element={
              <Suspense fallback={<div className="p-8 text-center">Loading Companies...</div>}>
                <Companies />
              </Suspense>
            } />
            
            <Route path="recruiters" element={
              <Suspense fallback={<div className="p-8 text-center">Loading...</div>}>
                <Recruiters />
              </Suspense>
            } />

            <Route path="notifications" element={
              <Suspense fallback={<div className="p-8 text-center">Loading...</div>}>
                <Notifications />
              </Suspense>
            } />

            <Route path="scheduler" element={
              <Suspense fallback={<div className="p-8 text-center">Loading...</div>}>
                <Scheduler />
              </Suspense>
            } />

            <Route path="health" element={
              <Suspense fallback={<div className="p-8 text-center">Loading...</div>}>
                <Health />
              </Suspense>
            } />

            <Route path="logs" element={
              <Suspense fallback={<div className="p-8 text-center">Loading...</div>}>
                <Logs />
              </Suspense>
            } />

            <Route path="settings" element={
              <Suspense fallback={<div className="p-8 text-center">Loading...</div>}>
                <Settings />
              </Suspense>
            } />
          </Route>
          
          <Route path="*" element={<div className="min-h-screen flex items-center justify-center text-3xl font-bold">404 - Not Found</div>} />
        </Routes>
      </BrowserRouter>
    </QueryClientProvider>
  )
}

export default App
