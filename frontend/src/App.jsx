import React from 'react';
import { BrowserRouter, Route, Routes } from 'react-router-dom';
import DashboardLayout from './layouts/DashboardLayout';
import OrderDeskPage from './pages/OrderDeskPage';
import BroadcastStudioPage from './pages/BroadcastStudioPage';
import BulbulLabPage from './pages/BulbulLabPage';
import DistributorWorkspacePage from './pages/DistributorWorkspacePage';
import IntegrationsPage from './pages/IntegrationsPage';

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route element={<DashboardLayout />}>
          <Route path="/" element={<OrderDeskPage />} />
          <Route path="/broadcast" element={<BroadcastStudioPage />} />
          <Route path="/lab" element={<BulbulLabPage />} />
          <Route path="/distributor" element={<DistributorWorkspacePage />} />
          <Route path="/integrations" element={<IntegrationsPage />} />
        </Route>
      </Routes>
    </BrowserRouter>
  );
}
