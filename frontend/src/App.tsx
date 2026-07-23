import { Navigate, Route, Routes } from "react-router-dom";

import { AppShell } from "./components/AppShell";
import { DashboardPage } from "./pages/DashboardPage";
import { DealerDetailPage } from "./pages/DealerDetailPage";
import { DealersPage } from "./pages/DealersPage";
import { OpportunityDetailPage } from "./pages/OpportunityDetailPage";
import { OpportunitiesPage } from "./pages/OpportunitiesPage";
import { SaleDetailPage } from "./pages/SaleDetailPage";
import { SalesPage } from "./pages/SalesPage";

export function App() {
  return <Routes><Route element={<AppShell/>}>
    <Route index element={<DashboardPage/>}/>
    <Route path="sales" element={<SalesPage/>}/><Route path="sales/:id" element={<SaleDetailPage/>}/>
    <Route path="dealers" element={<DealersPage/>}/><Route path="dealers/:id" element={<DealerDetailPage/>}/>
    <Route path="opportunities" element={<OpportunitiesPage/>}/><Route path="opportunities/:id" element={<OpportunityDetailPage/>}/>
    <Route path="*" element={<Navigate to="/" replace/>}/>
  </Route></Routes>;
}
