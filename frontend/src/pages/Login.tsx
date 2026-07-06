import React from "react"
import { useNavigate } from "react-router-dom"
import { Card, CardHeader, CardTitle, CardContent } from "@/components/ui/card"
import { Button } from "@/components/ui/button"

export default function Login() {
  const navigate = useNavigate()

  const handleLogin = (role: string) => {
    localStorage.setItem("X-User-Role", role)
    navigate("/dashboard")
  }

  return (
    <div className="min-h-screen bg-background flex flex-col items-center justify-center p-4">
      <div className="w-full max-w-md animate-slide-up">
        <div className="text-center mb-8">
          <h1 className="text-4xl font-bold text-primary mb-2">InternWatch AI</h1>
          <p className="text-muted-foreground">Internal Placement Portal</p>
        </div>
        
        <Card>
          <CardHeader>
            <CardTitle className="text-xl text-center">Mock Authentication</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <p className="text-sm text-muted-foreground text-center mb-6">
              Select a role to continue. This sets a mock header for the API since JWT is not yet implemented on the backend.
            </p>
            <Button className="w-full" size="lg" onClick={() => handleLogin("ADMIN")}>
              Login as Administrator
            </Button>
            <Button className="w-full" variant="secondary" size="lg" onClick={() => handleLogin("PLACEMENT_OFFICER")}>
              Login as Placement Officer
            </Button>
            <Button className="w-full" variant="outline" size="lg" onClick={() => handleLogin("VIEWER")}>
              Login as Viewer
            </Button>
          </CardContent>
        </Card>
      </div>
    </div>
  )
}
