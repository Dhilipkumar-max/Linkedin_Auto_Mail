import React, { useState } from "react"
import { useInternships } from "@/api/queries"
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table"
import { Badge } from "@/components/ui/badge"
import { Input } from "@/components/ui/input"
import { Button } from "@/components/ui/button"
import { Search, Download } from "lucide-react"

export default function Internships() {
  const [page, setPage] = useState(1)
  const [keyword, setKeyword] = useState("")
  const [searchInput, setSearchInput] = useState("")

  const { data, isLoading } = useInternships({
    page,
    size: 15,
    keyword: keyword || undefined
  })

  const handleSearch = (e: React.FormEvent) => {
    e.preventDefault()
    setKeyword(searchInput)
    setPage(1)
  }

  const handleExportCSV = () => {
    window.location.href = `/api/v1/dashboard/export?format=csv`
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">
        <h2 className="text-3xl font-bold tracking-tight">Internships</h2>
        
        <div className="flex w-full sm:w-auto items-center gap-2">
          <form onSubmit={handleSearch} className="flex flex-1 items-center gap-2">
            <Input 
              placeholder="Search title, company, skills..." 
              value={searchInput}
              onChange={(e) => setSearchInput(e.target.value)}
              className="w-full sm:w-64"
            />
            <Button type="submit" size="icon" variant="secondary">
              <Search className="w-4 h-4" />
            </Button>
          </form>
          <Button variant="outline" onClick={handleExportCSV}>
            <Download className="w-4 h-4 mr-2" />
            Export
          </Button>
        </div>
      </div>

      <div className="rounded-md border bg-card">
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>Title</TableHead>
              <TableHead>Company</TableHead>
              <TableHead>Location</TableHead>
              <TableHead>Work Mode</TableHead>
              <TableHead>Status</TableHead>
              <TableHead className="text-right">Score</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {isLoading ? (
              <TableRow>
                <TableCell colSpan={6} className="h-24 text-center">Loading...</TableCell>
              </TableRow>
            ) : !data || data.items.length === 0 ? (
              <TableRow>
                <TableCell colSpan={6} className="h-24 text-center">No internships found.</TableCell>
              </TableRow>
            ) : (
              data.items.map((intern) => (
                <TableRow key={intern.id} className="cursor-pointer hover:bg-muted/50">
                  <TableCell className="font-medium">{intern.title}</TableCell>
                  <TableCell>{intern.company_name || "Unknown"}</TableCell>
                  <TableCell>{intern.location || "N/A"}</TableCell>
                  <TableCell>
                    {intern.work_mode && (
                      <Badge variant="outline">{intern.work_mode}</Badge>
                    )}
                  </TableCell>
                  <TableCell>
                    <Badge variant={intern.status === "NEW" ? "default" : "secondary"}>
                      {intern.status}
                    </Badge>
                  </TableCell>
                  <TableCell className="text-right">
                    {intern.opportunity_score ? (
                      <span className={`font-bold ${intern.opportunity_score >= 80 ? 'text-primary' : ''}`}>
                        {intern.opportunity_score}/100
                      </span>
                    ) : (
                      <span className="text-muted-foreground">-</span>
                    )}
                  </TableCell>
                </TableRow>
              ))
            )}
          </TableBody>
        </Table>
      </div>

      {/* Pagination Controls */}
      {data && (
        <div className="flex items-center justify-between">
          <p className="text-sm text-muted-foreground">
            Showing <span className="font-medium">{((page - 1) * data.size) + 1}</span> to <span className="font-medium">{Math.min(page * data.size, data.total)}</span> of{" "}
            <span className="font-medium">{data.total}</span> results
          </p>
          <div className="flex gap-2">
            <Button 
              variant="outline" 
              size="sm" 
              onClick={() => setPage(p => Math.max(1, p - 1))}
              disabled={page === 1}
            >
              Previous
            </Button>
            <Button 
              variant="outline" 
              size="sm" 
              onClick={() => setPage(p => p + 1)}
              disabled={page * data.size >= data.total}
            >
              Next
            </Button>
          </div>
        </div>
      )}
    </div>
  )
}
