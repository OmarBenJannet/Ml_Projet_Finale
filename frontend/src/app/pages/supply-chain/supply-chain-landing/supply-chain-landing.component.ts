import { Component } from '@angular/core';
import { CommonModule } from '@angular/common';
import { RouterModule } from '@angular/router';

@Component({
  selector: 'app-supply-chain-landing',
  standalone: true,
  imports: [CommonModule, RouterModule],
  template: `
    <div class="landing-container">
      <header class="landing-header">
        <h1>Supply Chain</h1>
        <p>Gérez vos flux et vos partenaires avec précision.</p>
      </header>

      <div class="objective-section">
        <h2 class="objective-title">Pilotage Décisionnel</h2>
        <div class="choice-grid">
        <!-- Classification -->
        <div class="choice-card glass-panel" routerLink="/supply-chain/classification">
          <div class="card-icon">🛡️</div>
          <h3>Diagnostic de Risque</h3>
          <p>Identifiez si vos fournisseurs sont critiques ou de routine.</p>
          <div class="card-btn">Ouvrir l'analyse</div>
        </div>

        <!-- Clustering -->
        <div class="choice-card glass-panel" routerLink="/supply-chain/clustering">
          <div class="card-icon">🎯</div>
          <h3>Positionnement Marché</h3>
          <p>Situez vos partenaires par rapport au reste du marché.</p>
          <div class="card-btn">Ouvrir l'analyse</div>
        </div>

        <!-- Regression -->
        <div class="choice-card glass-panel" routerLink="/supply-chain/regression">
          <div class="card-icon">💰</div>
          <h3>Simulation Budgétaire</h3>
          <p>Estimez vos dépenses futures et vos besoins en trésorerie.</p>
          <div class="card-btn">Ouvrir l'analyse</div>
        </div>

        <!-- Time Series -->
        <div class="choice-card glass-panel" routerLink="/supply-chain/time-series">
          <div class="card-icon">🚨</div>
          <h3>Alerte Flux & Rupture</h3>
          <p>Anticipez les ruptures de stock et les variations de flux.</p>
          <div class="card-btn">Ouvrir l'analyse</div>
        </div>
      </div>
    </div>
  `,
  styles: [`
    .landing-container {
      max-width: 1100px;
      margin: 0 auto;
      padding: 1rem 0;
      animation: slideUp 0.5s ease-out;
    }

    .landing-header {
      margin-bottom: 3.5rem;
      border-left: 5px solid var(--accent-primary);
      padding-left: 1.5rem;
    }

    .landing-header h1 {
      font-size: 2.5rem;
      font-weight: 800;
      margin-bottom: 0.5rem;
      color: #fff;
    }

    .landing-header h1 span {
      color: var(--accent-primary);
    }

    .landing-header p {
      font-size: 1.1rem;
      color: var(--text-muted);
    }

    .objective-section {
      margin-bottom: 2rem;
    }

    .objective-title {
      font-size: 1.5rem;
      font-weight: 800;
      color: var(--accent-primary);
      text-transform: uppercase;
      letter-spacing: 0.1em;
      margin-bottom: 2rem;
      display: flex;
      align-items: center;
      gap: 1rem;
    }

    .objective-title::after {
      content: '';
      flex: 1;
      height: 1px;
      background: linear-gradient(to right, var(--accent-primary), transparent);
    }

    .choice-grid {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(240px, 1fr));
      gap: 2rem;
    }

    .choice-card {
      padding: 2rem;
      cursor: pointer;
      transition: all 0.3s;
      display: flex;
      flex-direction: column;
      border: 1px solid rgba(255,255,255,0.05);
    }

    .choice-card:hover {
      transform: translateY(-5px);
      border-color: var(--accent-primary);
      background: rgba(99, 102, 241, 0.05);
    }

    .card-icon {
      font-size: 2.5rem;
      margin-bottom: 1.5rem;
    }

    .choice-card h3 {
      font-size: 1.25rem;
      color: #fff;
      margin: 0 0 0.75rem;
      font-family: 'Outfit', sans-serif;
    }

    .choice-card p {
      color: var(--text-muted);
      font-size: 0.95rem;
      line-height: 1.5;
      margin-bottom: 1.5rem;
      flex: 1;
    }

    .card-btn {
      font-size: 0.8rem;
      font-weight: 700;
      text-transform: uppercase;
      color: var(--accent-primary);
      letter-spacing: 0.05em;
    }

    @keyframes slideUp {
      from { opacity: 0; transform: translateY(30px); }
      to { opacity: 1; transform: translateY(0); }
    }
  `]
})
export class SupplyChainLandingComponent {}
