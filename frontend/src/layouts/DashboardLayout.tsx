import React, { useState, useEffect } from "react"
import { Outlet, Link, useLocation } from "react-router-dom"
import { 
  LayoutDashboard, 
  Briefcase, 
  Building2, 
  Users, 
  Bell, 
  CalendarClock, 
  Activity, 
  FileText, 
  Settings,
  LogOut,
  Menu
} from "lucide-react"

const navigation = [
  { name: "Dashboard", href: "/dashboard", icon: LayoutDashboard },
  { name: "Internships", href: "/internships", icon: Briefcase },
  { name: "Companies", href: "/companies", icon: Building2 },
  { name: "Recruiters", href: "/recruiters", icon: Users },
  { name: "Notifications", href: "/notifications", icon: Bell },
  { name: "Scheduler", href: "/scheduler", icon: CalendarClock },
  { name: "System Health", href: "/health", icon: Activity },
  { name: "Logs", href: "/logs", icon: FileText },
  { name: "Settings", href: "/settings", icon: Settings },
]

export default function DashboardLayout() {
  const [sidebarOpen, setSidebarOpen] = useState(false)
  const location = useLocation()
  
  const [theme, setTheme] = useState<"light" | "dark">(
    (localStorage.getItem("theme") as "light" | "dark") || "light"
  )

  useEffect(() => {
    const root = window.document.documentElement
    root.classList.remove("light", "dark")
    root.classList.add(theme)
    localStorage.setItem("theme", theme)
  }, [theme])

  const toggleTheme = () => {
    setTheme(theme === "light" ? "dark" : "light")
  }

  return (
    <div className="min-h-screen bg-background">
      {/* Mobile sidebar */}
      {sidebarOpen && (
        <div className="fixed inset-0 z-50 lg:hidden">
          <div className="fixed inset-0 bg-black/80" onClick={() => setSidebarOpen(false)} />
          <div className="fixed inset-y-0 left-0 w-64 bg-card border-r flex flex-col p-4 animate-slide-up">
            <h1 className="text-xl font-bold text-primary mb-6">InternWatch AI</h1>
            <nav className="space-y-2 flex-1">
              {navigation.map((item) => {
                const isActive = location.pathname.startsWith(item.href)
                return (
                  <Link
                    key={item.name}
                    to={item.href}
                    onClick={() => setSidebarOpen(false)}
                    className={`flex items-center gap-3 px-3 py-2 rounded-md transition-colors ${
                      isActive ? "bg-primary text-primary-foreground" : "hover:bg-muted"
                    }`}
                  >
                    <item.icon className="w-5 h-5" />
                    {item.name}
                  </Link>
                )
              })}
            </nav>
            <Link to="/login" className="flex items-center gap-3 px-3 py-2 text-destructive hover:bg-destructive/10 rounded-md">
              <LogOut className="w-5 h-5" />
              Logout
            </Link>
          </div>
        </div>
      )}

      {/* Desktop sidebar */}
      <div className="hidden lg:fixed lg:inset-y-0 lg:flex lg:w-64 lg:flex-col lg:border-r lg:bg-card">
        <div className="flex h-16 shrink-0 items-center px-6 border-b">
          <h1 className="text-xl font-bold text-primary">InternWatch AI</h1>
        </div>
        <nav className="flex flex-1 flex-col p-4 space-y-1">
          {navigation.map((item) => {
            const isActive = location.pathname.startsWith(item.href)
            return (
              <Link
                key={item.name}
                to={item.href}
                className={`flex items-center gap-3 px-3 py-2 rounded-md transition-colors ${
                  isActive ? "bg-primary text-primary-foreground" : "hover:bg-muted"
                }`}
              >
                <item.icon className="w-5 h-5" />
                {item.name}
              </Link>
            )
          })}
          <div className="mt-auto">
            <Link to="/login" className="flex items-center gap-3 px-3 py-2 text-destructive hover:bg-destructive/10 rounded-md">
              <LogOut className="w-5 h-5" />
              Logout
            </Link>
          </div>
        </nav>
      </div>

      {/* Main content */}
      <div className="lg:pl-64 flex flex-col min-h-screen">
        <header className="sticky top-0 z-40 flex h-16 shrink-0 items-center justify-between gap-x-4 border-b bg-background px-4 shadow-sm sm:px-6">
          <button type="button" className="-m-2.5 p-2.5 text-foreground lg:hidden" onClick={() => setSidebarOpen(true)}>
            <span className="sr-only">Open sidebar</span>
            <Menu className="h-6 w-6" aria-hidden="true" />
          </button>
          
          <div className="flex flex-1 gap-x-4 self-stretch lg:gap-x-6 justify-end items-center">
            <button 
              onClick={toggleTheme}
              className="p-2 text-muted-foreground hover:bg-muted rounded-full"
              title="Toggle Theme"
            >
              {theme === "light" ? "🌙" : "☀️"}
            </button>
            <div className="flex items-center gap-3 border-l pl-4">
              <div className="bg-primary/20 p-2 rounded-full text-primary font-bold w-10 h-10 flex items-center justify-center">
                AD
              </div>
              <div className="hidden md:block text-sm">
                <p className="font-medium text-foreground">Admin User</p>
                <p className="text-muted-foreground text-xs">admin@internwatch.ai</p>
              </div>
            </div>
          </div>
        </header>

        <main className="flex-1 p-6 lg:p-8 animate-fade-in">
          <Outlet />
        </main>
      </div>
    </div>
  )
}
