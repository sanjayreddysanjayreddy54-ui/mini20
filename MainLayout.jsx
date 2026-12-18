import React from "react";
import Header from "./Header";
import DatasetAssistantPanel from "./DatasetAssistantPanel";

export function MainLayout({ children, isConnected, loading, version }) {
  return (
    <div className="min-h-screen flex flex-col bg-slate-50">
      <Header isConnected={isConnected} loading={loading} version={version} />
      <div className="flex-1 flex flex-col md:flex-row w-full items-stretch">
        <main className="flex-1 min-w-0 max-w-7xl w-full mx-auto px-4 sm:px-6 lg:px-8 py-8">
          {children}
        </main>
        <DatasetAssistantPanel />
      </div>
    </div>
  );
}

export default MainLayout;
