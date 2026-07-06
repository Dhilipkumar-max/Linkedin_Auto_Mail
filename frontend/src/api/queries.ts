import { useQuery } from "@tanstack/react-query";
import { apiClient } from "./client";
import { DashboardHomeStats, PaginatedResponse, Internship, InternshipDetail, Company, Recruiter, Analytics } from "./types";

export const useDashboardHome = () => {
  return useQuery<DashboardHomeStats>({
    queryKey: ["dashboard", "home"],
    queryFn: async () => {
      const res = await apiClient.get("/dashboard/home");
      return res.data;
    },
    refetchInterval: 60000, // Refresh every minute
  });
};

export const useInternships = (params: any) => {
  return useQuery<PaginatedResponse<Internship>>({
    queryKey: ["dashboard", "internships", params],
    queryFn: async () => {
      const res = await apiClient.get("/dashboard/internships", { params });
      return res.data;
    },
  });
};

export const useInternshipDetail = (id: string) => {
  return useQuery<InternshipDetail>({
    queryKey: ["dashboard", "internships", id],
    queryFn: async () => {
      const res = await apiClient.get(`/dashboard/internships/${id}`);
      return res.data;
    },
    enabled: !!id,
  });
};

export const useCompanies = (page: number, size: number) => {
  return useQuery<PaginatedResponse<Company>>({
    queryKey: ["dashboard", "companies", page, size],
    queryFn: async () => {
      const res = await apiClient.get("/dashboard/companies", { params: { page, size } });
      return res.data;
    },
  });
};

export const useRecruiters = (page: number, size: number) => {
  return useQuery<PaginatedResponse<Recruiter>>({
    queryKey: ["dashboard", "recruiters", page, size],
    queryFn: async () => {
      const res = await apiClient.get("/dashboard/recruiters", { params: { page, size } });
      return res.data;
    },
  });
};

export const useAnalytics = () => {
  return useQuery<Analytics>({
    queryKey: ["dashboard", "analytics"],
    queryFn: async () => {
      const res = await apiClient.get("/dashboard/analytics");
      return res.data;
    },
  });
};
