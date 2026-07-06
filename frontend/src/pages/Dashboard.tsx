import React from "react"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { useDashboardHome, useAnalytics } from "@/api/queries"
import { Briefcase, Building2, Bell, CheckCircle2, AlertCircle } from "lucide-react"

export default function Dashboard() {
  const { data: stats, isLoading: statsLoading, error: statsError } = useDashboardHome()
  const { data: analytics } = useAnalytics()

  if (statsLoading) {
    return <div className="p-8 text-center text-muted-foreground animate-pulse">Loading dashboard...</div>
  }

  if (statsError || !stats) {
    return <div className="p-8 text-center text-destructive">Failed to load dashboard. Ensure the backend is running.</div>
  }

  return (
    <div className="space-y-6">
      <div className="flex justify-between items-center">
        <h2 className="text-3xl font-bold tracking-tight">Overview</h2>
      </div>

      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
        {/* KPI 1 */}
        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Total Internships</CardTitle>
            <Briefcase className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{stats.total_internships}</div>
            <p className="text-xs text-muted-foreground">+{stats.this_week_internships} this week</p>
          </CardContent>
        </Card>
        
        {/* KPI 2 */}
        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Companies Tracking</CardTitle>
            <Building2 className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{stats.total_companies}</div>
            <p className="text-xs text-muted-foreground">Total mapped entities</p>
          </CardContent>
        </Card>

        {/* KPI 3 */}
        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Avg Opportunity Score</CardTitle>
            <CheckCircle2 className="h-4 w-4 text-primary" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold text-primary">{stats.avg_opportunity_score}/100</div>
            <p className="text-xs text-muted-foreground">Across all processed posts</p>
          </CardContent>
        </Card>

        {/* KPI 4 */}
        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Pending Notifications</CardTitle>
            <Bell className="h-4 w-4 text-accent" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{stats.pending_notifications}</div>
            <p className="text-xs text-muted-foreground">{stats.notifications_sent} total sent</p>
          </CardContent>
        </Card>
      </div>

      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-7">
        <Card className="col-span-4">
          <CardHeader>
            <CardTitle>System Health</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="space-y-4">
              <div className="flex items-center">
                <div className="w-4 h-4 rounded-full bg-primary mr-3" />
                <span className="flex-1 font-medium">Core System</span>
                <span className="text-muted-foreground">{stats.system_health}</span>
              </div>
              <div className="flex items-center">
                <div className="w-4 h-4 rounded-full bg-primary mr-3" />
                <span className="flex-1 font-medium">Scheduler</span>
                <span className="text-muted-foreground">{stats.scheduler_status}</span>
              </div>
              <div className="flex items-center">
                <div className="w-4 h-4 rounded-full bg-yellow-500 mr-3" />
                <span className="flex-1 font-medium">LinkedIn Session</span>
                <span className="text-muted-foreground">{stats.linkedin_session_status}</span>
              </div>
            </div>
          </CardContent>
        </Card>
        
        <Card className="col-span-3">
          <CardHeader>
            <CardTitle>Recent Activity (Analytics)</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="text-sm text-muted-foreground">
              {analytics ? (
                 <p>Analytics loaded. Awaiting chart implementation.</p>
              ) : (
                 <p>Loading analytics...</p>
              )}
            </div>
          </CardContent>
        </Card>
      </div>
    </div>
  )
}
