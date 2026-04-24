import { Routes } from '@angular/router';
import { authGuard } from './guards/auth.guard';

export const routes: Routes = [
  {
    path: 'login',
    loadComponent: () => import('./pages/login/login.component').then(m => m.LoginComponent)
  },
  {
    path: '',
    loadComponent: () => import('./pages/main-layout/main-layout.component').then(m => m.MainLayoutComponent),
    canActivate: [authGuard],
    children: [
      { path: '', redirectTo: 'home', pathMatch: 'full' },
      {
        path: 'home',
        loadComponent: () => import('./pages/home/home.component').then(m => m.HomeComponent)
      },
      {
        path: 'dashboard',
        loadComponent: () => import('./pages/dashboard/dashboard.component').then(m => m.DashboardComponent)
      },
      {
        path: 'finance',
        loadComponent: () => import('./pages/finance/finance.component').then(m => m.FinanceComponent)
      },
      {
        path: 'vente',
        loadComponent: () => import('./pages/vente/vente.component').then(m => m.VenteComponent)
      },
      {
        path: 'executive',
        loadComponent: () => import('./pages/executive/executive.component').then(m => m.ExecutiveComponent)
      },
      {
        path: 'supply-chain',
        loadComponent: () => import('./pages/supply-chain/supply-chain-landing/supply-chain-landing.component').then(m => m.SupplyChainLandingComponent)
      },
      {
        path: 'supply-chain/classification',
        loadComponent: () => import('./pages/supply-chain/classification/classification.component').then(m => m.ClassificationComponent)
      },
      {
        path: 'supply-chain/clustering',
        loadComponent: () => import('./pages/supply-chain/clustering/clustering.component').then(m => m.ClusteringComponent)
      },
      {
        path: 'supply-chain/regression',
        loadComponent: () => import('./pages/supply-chain/regression/regression.component').then(m => m.RegressionComponent)
      },
      {
        path: 'supply-chain/time-series',
        loadComponent: () => import('./pages/supply-chain/time-series/time-series.component').then(m => m.TimeSeriesComponent)
      }
    ]
  },
  { path: '**', redirectTo: '' }
];
