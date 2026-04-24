import { Component, OnInit, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { SupplyChainService } from '../../../services/supply-chain.service';
import { HttpClient } from '@angular/common/http';

@Component({
  selector: 'app-regression',
  standalone: true,
  imports: [CommonModule, FormsModule],
  template: `
    <div class="module-header">
      <h1>Simulation Budgétaire (IA)</h1>
      <p>Combien vais-je dépenser avec ce fournisseur ?</p>
    </div>

    <div class="module-content">
      <div class="controls-card">
        <div class="form-group">
          <label>Sélection du Fournisseur</label>
          <select [(ngModel)]="selectedSid" (change)="onSupplierChange()">
            <option [value]="null">-- Sélectionner --</option>
            <option *ngFor="let s of fournisseurs()" [value]="s.id_fournisseur">{{ s.nom_fournisseur }}</option>
          </select>
        </div>

        <div class="grid-inputs">
          <div class="form-group">
            <label>Quantités prévues</label>
            <input type="number" [(ngModel)]="quantites">
          </div>
          <div class="form-group">
            <label>Délai de paiement (Jours)</label>
            <input type="number" [(ngModel)]="delai">
          </div>
          <div class="form-group">
            <label>Panier moyen (TND)</label>
            <input type="number" [(ngModel)]="panier">
          </div>
        </div>

        <button class="btn-primary" (click)="predict()" [disabled]="!selectedSid || loading()">
          {{ loading() ? 'Calcul IA...' : 'Estimer mon Budget' }}
        </button>
      </div>

      <div *ngIf="result()" class="results-panel">
        <div class="budget-main">
          <span class="budget-label">BUDGET PRÉVISIONNEL</span>
          <span class="budget-value">{{ result().prediction.montant_predit | number:'1.0-0' }} TND</span>
        </div>
        
        <div class="budget-info">
          <p><strong>Conseil Budgétaire :</strong> 
            Provisionnez entre 
            <span class="hl">{{ (result().prediction.ic_bas > 0 ? result().prediction.ic_bas : result().prediction.montant_predit * 0.8) | number:'1.0-0' }}</span> 
            et 
            <span class="hl">{{ result().prediction.ic_haut | number:'1.0-0' }}</span> TND 
            pour couvrir l'incertitude du marché.
          </p>
        </div>

        <div class="confidence-meter">
          <div class="conf-label">
            <span>Fiabilité de l'estimation</span>
            <span class="conf-value">{{ result().confiance_pct }}%</span>
          </div>
          <div class="conf-bar-bg">
            <div class="conf-bar-fill" [style.width.%]="result().confiance_pct"></div>
          </div>
          <div class="rel-text" style="margin-top: 0.5rem; font-size: 0.8rem; color: #64748b; font-style: italic;">
            Basé sur un historique de {{ result().prediction.rmse | number:'1.0-0' }} TND de variations moyennes.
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
      text-align: center;
    }
    .budget-main { display: flex; flex-direction: column; gap: 0.5rem; margin-bottom: 2rem; }
    .budget-label { color: #94a3b8; font-weight: 700; letter-spacing: 2px; font-size: 0.85rem; }
    .budget-value { color: #fbbf24; font-size: 4rem; font-weight: 900; }
    
    .budget-info { background: rgba(255,255,255,0.03); padding: 1.5rem; border-radius: 12px; margin-bottom: 2rem; }
    .budget-info p { margin: 0; color: #e2e8f0; font-size: 1.1rem; line-height: 1.6; }
    .hl { color: #38bdf8; font-weight: 800; border-bottom: 2px solid #38bdf8; }

    .reliability-card { background: rgba(0,0,0,0.2); padding: 1.25rem; border-radius: 12px; }
    .rel-header { font-size: 0.8rem; color: #94a3b8; margin-bottom: 0.75rem; text-transform: uppercase; }
    .rel-bar-bg { height: 6px; background: rgba(255,255,255,0.1); border-radius: 3px; margin-bottom: 0.75rem; overflow: hidden; }
    .rel-bar-fill { height: 100%; background: #fbbf24; }
    .rel-text { font-size: 0.85rem; color: #64748b; font-style: italic; }
  `]
})
export class RegressionComponent implements OnInit {
  fournisseurs = signal<any[]>([]);
  selectedSid: number | null = null;
  quantites = 0;
  delai = 45;
  panier = 0;
  startDate = '2025-01-01';
  endDate = '2026-12-31';
  loading = signal(false);
  result = signal<any>(null);

  constructor(private scService: SupplyChainService, private http: HttpClient) {}

  ngOnInit() {
    this.scService.getFournisseurs().subscribe(res => {
      this.fournisseurs.set(res.matches);
    });
  }

  onSupplierChange() {
    this.result.set(null);
    if (this.selectedSid) {
      this.http.get<any>(`/api/pilotage/context/${this.selectedSid}`).subscribe(ctx => {
        this.quantites = ctx.quantites_prevues_default;
        this.delai = ctx.delai_paiement_default;
        this.panier = ctx.panier_moyen;
      });
    }
  }

  predict() {
    if (!this.selectedSid) return;
    this.loading.set(true);
    this.scService.predictRegression({
      supplier_id: this.selectedSid,
      quantites_prevues: this.quantites,
      delai_paiement: this.delai,
      panier_moyen: this.panier,
      date_debut: this.startDate,
      date_fin: this.endDate
    }).subscribe({
      next: res => {
        this.result.set(res);
        this.loading.set(false);
      },
      error: () => this.loading.set(false)
    });
  }
}
