import { Component } from '@angular/core';
import { CommonModule } from '@angular/common';
import { RouterModule } from '@angular/router';

@Component({
  selector: 'app-home',
  standalone: true,
  imports: [CommonModule, RouterModule],
  template: `
    <div class="home-container">
      <header class="home-header">
        <h1>Bienvenue sur <span>SOUGUI</span></h1>
      </header>

      <div class="quick-access-grid">
        <!-- Finance Card -->
        <div class="access-card glass-panel" routerLink="/finance">
          <div class="card-icon">📊</div>
          <h3>Performance Finance</h3>
          <p>Analyse des revenus, coûts et marges opérationnelles.</p>
          <div class="card-footer">Accéder →</div>
        </div>

        <!-- Supply Chain Card -->
        <div class="access-card glass-panel" routerLink="/supply-chain">
          <div class="card-icon">🔗</div>
          <h3>Supply Chain</h3>
          <p>Optimisation intelligente des flux et des risques fournisseurs.</p>
          <div class="card-footer">Accéder →</div>
        </div>

        <!-- Sales Card -->
        <div class="access-card glass-panel" routerLink="/vente">
          <div class="card-icon">💰</div>
          <h3>Analyse des Ventes</h3>
          <p>Suivi des KPIs commerciaux et performance produits.</p>
          <div class="card-footer">Accéder →</div>
        </div>

        <!-- Executive Card -->
        <div class="access-card glass-panel" routerLink="/executive">
          <div class="card-icon">👔</div>
          <h3>Executive Dashboard</h3>
          <p>Vue d'ensemble stratégique pour la direction.</p>
          <div class="card-footer">Accéder →</div>
        </div>
      </div>
    </div>
  `,
  styles: [`
    .home-container {
      max-width: 1200px;
      margin: 0 auto;
      padding: 2rem 0;
      animation: fadeIn 0.6s ease-out;
    }

    .home-header {
      text-align: center;
      margin-bottom: 4rem;
    }

    .home-header h1 {
      font-size: 3.5rem;
      font-weight: 800;
      margin-bottom: 1rem;
      color: #fff;
    }

    .home-header h1 span {
      background: linear-gradient(135deg, var(--accent-primary), var(--accent-secondary));
      -webkit-background-clip: text;
      -webkit-text-fill-color: transparent;
    }

    .quick-access-grid {
      display: grid;
      grid-template-columns: repeat(2, 1fr);
      gap: 2.5rem;
      max-width: 900px;
      margin: 0 auto;
    }

    .access-card {
      padding: 2.5rem;
      cursor: pointer;
      transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
      display: flex;
      flex-direction: column;
      height: 100%;
    }

    .access-card:hover {
      transform: translateY(-8px);
      border-color: var(--accent-primary);
      box-shadow: 0 20px 40px rgba(0, 0, 0, 0.4), 0 0 20px rgba(99, 102, 241, 0.1);
    }

    .card-icon {
      font-size: 3rem;
      margin-bottom: 1.5rem;
    }

    .access-card h3 {
      font-size: 1.5rem;
      margin: 0 0 1rem;
      color: #fff;
      font-family: 'Outfit', sans-serif;
    }

    .access-card p {
      color: var(--text-muted);
      line-height: 1.6;
      margin-bottom: 2rem;
      flex: 1;
    }

    .card-footer {
      font-weight: 700;
      color: var(--accent-primary);
      font-size: 0.9rem;
      text-transform: uppercase;
      letter-spacing: 0.1em;
      margin-top: auto;
    }

    @keyframes fadeIn {
      from { opacity: 0; transform: translateY(20px); }
      to { opacity: 1; transform: translateY(0); }
    }
  `]
})
export class HomeComponent {}
