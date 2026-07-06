import React, { useState } from "react"
import { useCompanies } from "@/api/queries"
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table"
import { Button } from "@/components/ui/button"

export default function Companies() {
  const [page, setPage] = useState(1)
  const { data, isLoading } = useCompanies(page, 20)

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">
        <h2 className="text-3xl font-bold tracking-tight">Companies</h2>
      </div>

      <div className="rounded-md border bg-card">
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>Company Name</TableHead>
              <TableHead className="text-right">Internships Mapped</TableHead>
              <TableHead className="text-right">Recruiters Found</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {isLoading ? (
              <TableRow>
                <TableCell colSpan={3} className="h-24 text-center">Loading companies...</TableCell>
              </TableRow>
            ) : !data || data.items.length === 0 ? (
              <TableRow>
                <TableCell colSpan={3} className="h-24 text-center">No companies found.</TableCell>
              </TableRow>
            ) : (
              data.items.map((company) => (
                <TableRow key={company.id} className="hover:bg-muted/50">
                  <TableCell className="font-medium">
                    {company.name}
                    {company.linkedin_url && (
                      <a 
                        href={company.linkedin_url} 
                        target="_blank" 
                        rel="noreferrer"
                        className="ml-2 text-xs text-primary hover:underline"
                        onClick={(e) => e.stopPropagation()}
                      >
                        [LinkedIn]
                      </a>
                    )}
                  </TableCell>
                  <TableCell className="text-right">{company.internship_count}</TableCell>
                  <TableCell className="text-right">{company.recruiter_count}</TableCell>
                </TableRow>
              ))
            )}
          </TableBody>
        </Table>
      </div>

      {data && (
        <div className="flex items-center justify-between">
          <p className="text-sm text-muted-foreground">
            Showing <span className="font-medium">{((page - 1) * data.size) + 1}</span> to <span className="font-medium">{Math.min(page * data.size, data.total)}</span> of{" "}
            <span className="font-medium">{data.total}</span> results
          </p>
          <div className="flex gap-2">
            <Button variant="outline" size="sm" onClick={() => setPage(p => Math.max(1, p - 1))} disabled={page === 1}>
              Previous
            </Button>
            <Button variant="outline" size="sm" onClick={() => setPage(p => p + 1)} disabled={page * data.size >= data.total}>
              Next
            </Button>
          </div>
        </div>
      )}
    </div>
  )
}
