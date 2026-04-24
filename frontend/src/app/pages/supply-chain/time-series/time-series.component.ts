import { Component, OnInit, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { SupplyChainService } from '../../../services/supply-chain.service';

@Component({
  selector: 'app-time-series',
  standalone: true,
  imports: [CommonModule, FormsModule],
  template: `
    <div class="module-header">
      <h1>Alerte Flux & Rupture</h1>
      <p>Est-ce que je risque de manquer de stock prochainement ?</p>
    </div>

    <div class="module-content">
      <div class="controls-card">
        <div class="form-group">
          <label>Fournisseur à surveiller</label>
          <select [(ngModel)]="selectedSid" (change)="onSupplierChange()">
            <option [value]="null">-- Sélectionner --</option>
            <option *ngFor="let s of fournisseurs()" [value]="s.id_fournisseur">{{ s.nom_fournisseur }}</option>
          </select>
        </div>

        <div class="grid-inputs">
          <div class="form-group">
            <label>Historique (Du)</label>
            <input type="date" [(ngModel)]="startDate">
          </div>
          <div class="form-group">
            <label>Historique (Au)</label>
            <input type="date" [(ngModel)]="endDate">
          </div>
          <div class="form-group">
            <label>Ajustement Futur (Facteur)</label>
            <input type="number" [(ngModel)]="adjustmentFactor" step="0.1" min="0.1" max="5">
          </div>
        </div>

        <button class="btn-primary" (click)="analyze()" [disabled]="!selectedSid || loading()">
          {{ loading() ? 'Analyse IA...' : 'Prédire les Flux' }}
        </button>
      </div>

      <div *ngIf="result()" class="results-panel">
        <div class="risk-indicator" [class.high]="result().rupture.niveau === 'Élevé'" [class.med]="result().rupture.niveau === 'Modéré'">
           <div class="risk-label">NIVEAU DE RISQUE DE RUPTURE</div>
           <div class="risk-value">{{ result().rupture.niveau }}</div>
           <div class="risk-desc">{{ result().rupture.detail }}</div>
        </div>

        <h2 class="table-title">Planning prévisionnel des commandes (6 mois)</h2>
        <div class="forecast-wrap">
          <table class="forecast-table">
            <thead>
              <tr>
                <th>Mois</th>
                <th>Volume prévu</th>
                <th>Incertitude</th>
              </tr>
            </thead>
            <tbody>
              <tr *ngFor="let row of getForecastRows()">
                <td>{{ row.label }}</td>
                <td class="hl">{{ row.value | number:'1.0-0' }}</td>
                <td>{{ row.low | number:'1.0-0' }} à {{ row.high | number:'1.0-0' }}</td>
              </tr>
            </tbody>
          </table>
        </div>

        <div class="confidence-meter">
          <div class="conf-label">
            <span>Indice de Confiance IA (Flux)</span>
            <span class="conf-value">{{ result().confiance_pct }}%</span>
          </div>
          <div class="conf-bar-bg">
            <div class="conf-bar-fill" [style.width.%]="result().confiance_pct"></div>
          </div>
        </div>
      </div>
    </div>
  `,
  styleUrl: '../shared-module.css',
  styles: [`
    .results-panel {
      margin-top: 2rem;
      padding: 2.5rem;
      border-radius: 20px;
      background: #1e293b;
      border: 1px solid #334155;
    }
    .risk-indicator {
      padding: 2rem;
      border-radius: 16px;
      background: #065f46; /* Vert par défaut */
      text-align: center;
      margin-bottom: 2.5rem;
    }
    .risk-indicator.med { background: #92400e; } /* Orange */
    .risk-indicator.high { background: #991b1b; animation: pulse-risk 1.5s infinite; } /* Rouge */
    
    @keyframes pulse-risk {
      0% { opacity: 1; }
      50% { opacity: 0.8; }
      100% { opacity: 1; }
    }

    .risk-label { font-size: 0.8rem; font-weight: 700; color: rgba(255,255,255,0.7); margin-bottom: 0.5rem; letter-spacing: 2px; }
    .risk-value { font-size: 2.5rem; font-weight: 900; color: #fff; margin-bottom: 1rem; }
    .risk-desc { color: rgba(255,255,255,0.9); font-size: 1rem; font-style: italic; }

    .table-title { font-size: 1rem; color: #94a3b8; margin-bottom: 1.25rem; text-transform: uppercase; }
    .forecast-wrap { background: rgba(0,0,0,0.2); border-radius: 12px; overflow: hidden; }
    .forecast-table { width: 100%; border-collapse: collapse; text-align: left; }
    .forecast-table th { padding: 1rem; background: rgba(255,255,255,0.05); color: #94a3b8; font-size: 0.85rem; }
    .forecast-table td { padding: 1rem; border-bottom: 1px solid rgba(255,255,255,0.05); color: #cbd5e1; }
    .forecast-table .hl { color: #fbbf24; font-weight: 800; font-size: 1.1rem; }
  `]
})
export class TimeSeriesComponent implements OnInit {
  fournisseurs = signal<any[]>([]);
  selectedSid: number | null = null;
  startDate = '2025-01-01';
  endDate = '2026-12-31';
  adjustmentFactor = 1.0;
  loading = signal(false);
  result = signal<any>(null);

  constructor(private scService: SupplyChainService) {}

  ngOnInit() {
    this.scService.getFournisseurs().subscribe(res => {
      this.fournisseurs.set(res.matches);
    });
  }

  onSupplierChange() {
    this.result.set(null);
  }

  getForecastRows() {
    if (!this.result()) return [];
    const labels = this.result().chart.data[3].x;
    const values = this.result().chart.data[3].y;
    const hi = this.result().chart.data[1].y;
    const lo = this.result().chart.data[2].y;
    
    const rows = [];
    for (let i = 0; i < labels.length; i++) {
      if (values[i] !== null && labels[i].startsWith('+')) {
        rows.push({
          label: labels[i],
          value: values[i],
          high: hi[i],
          low: lo[i]
        });
      }
    }
    return rows;
  }

  analyze() {
    if (!this.selectedSid) return;
    this.loading.set(true);
    this.scService.getFluxChart(this.selectedSid, this.startDate, this.endDate, this.adjustmentFactor).subscribe({
      next: res => {
        this.result.set(res);
        this.loading.set(false);
      },
      error: () => this.loading.set(false)
    });
  }
}
