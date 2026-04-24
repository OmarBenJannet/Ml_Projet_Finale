import { Component, OnInit, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { SupplyChainService } from '../../../services/supply-chain.service';
import { HttpClient } from '@angular/common/http';

@Component({
  selector: 'app-classification',
  standalone: true,
  imports: [CommonModule, FormsModule],
  template: `
    <div class="module-header">
      <h1>Diagnostic de Risque Fournisseur</h1>
      <p>Est-ce que ce fournisseur est vital pour mon entreprise ?</p>
    </div>

    <div class="module-content">
      <div class="controls-card">
        <div class="form-group">
          <label>Choix du Fournisseur</label>
          <select [(ngModel)]="selectedSid" (change)="onSupplierChange()">
            <option [value]="null">-- Sélectionner --</option>
            <option *ngFor="let s of fournisseurs()" [value]="s.id_fournisseur">{{ s.nom_fournisseur }}</option>
          </select>
        </div>

        <div class="grid-inputs">
          <div class="form-group">
            <label>Date de début</label>
            <input type="date" [(ngModel)]="startDate">
          </div>
          <div class="form-group">
            <label>Date de fin</label>
            <input type="date" [(ngModel)]="endDate">
          </div>
        </div>

        <div class="grid-inputs">
          <div class="form-group">
            <label>Volume d’achat (TND)</label>
            <input type="number" [(ngModel)]="volume_achat">
          </div>
          <div class="form-group">
            <label>Importance Production (1-10)</label>
            <input type="number" [(ngModel)]="impact" min="1" max="10">
          </div>
          <div class="form-group">
            <label>Dépendance (1-10)</label>
            <input type="number" [(ngModel)]="dependance" min="1" max="10">
          </div>
        </div>

        <button class="btn-primary" (click)="analyze()" [disabled]="!selectedSid || loading()">
          {{ loading() ? 'Analyse IA...' : 'Lancer le Diagnostic' }}
        </button>
      </div>

      <div *ngIf="result()" class="results-panel" [class.danger-bg]="result().prediction.strategique">
        <div class="verdict-header">
           <span class="verdict-label">VERDICT :</span>
           <span class="verdict-value">{{ result().prediction.strategique ? 'FOURNISSEUR CRITIQUE' : 'FOURNISSEUR DE ROUTINE' }}</span>
        </div>
        
        <div class="summary-box">
          <p><strong>Conclusion :</strong> 
            {{ result().prediction.strategique ? 
               'Ce fournisseur est indispensable. Une rupture avec lui paralyserait votre activité.' : 
               'Ce fournisseur est secondaire. Vous pouvez le remplacer facilement sans impact majeur.' 
            }}
          </p>
        </div>

        <div class="action-card">
           <div class="action-title">Action à entreprendre :</div>
           <div class="action-text">{{ result().prediction.recommandation }}</div>
        </div>

        <div class="details-link" (click)="showDetails = !showDetails">
          {{ showDetails ? '- Masquer les indices techniques' : '+ Voir les indices techniques (IA)' }}
        </div>

        <div *ngIf="showDetails" class="technical-details">
          <div class="idx">Indice d'Alerte : {{ result().prediction.proba_strategique_pct }}%</div>
          <div class="idx">Indice de Sécurité : {{ result().prediction.proba_standard_pct }}%</div>
        </div>

        <div class="confidence-meter">
          <div class="conf-label">
            <span>Indice de Confiance IA</span>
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
      background: #064e3b; /* Vert sombre pour routine */
      border: 2px solid #10b981;
    }
    .results-panel.danger-bg {
      background: #7f1d1d; /* Rouge sombre pour critique */
      border: 2px solid #ef4444;
      animation: pulse-border 2s infinite;
    }
    @keyframes pulse-border {
      0% { border-color: #ef4444; }
      50% { border-color: #fca5a5; }
      100% { border-color: #ef4444; }
    }
    .verdict-header { margin-bottom: 1.5rem; }
    .verdict-label { color: #cbd5e1; font-size: 1rem; margin-right: 10px; }
    .verdict-value { color: #fff; font-size: 2rem; font-weight: 900; letter-spacing: 1px; }
    
    .summary-box { background: rgba(0,0,0,0.2); padding: 1.5rem; border-radius: 12px; margin-bottom: 1.5rem; border-left: 5px solid #fff; }
    .summary-box p { margin: 0; color: #fff; font-size: 1.1rem; line-height: 1.5; }
    
    .action-card { background: #fff; padding: 1.5rem; border-radius: 12px; color: #111827; }
    .action-title { font-weight: 800; text-transform: uppercase; font-size: 0.85rem; color: #4b5563; margin-bottom: 0.5rem; }
    .action-text { font-size: 1.1rem; font-weight: 600; color: #000; }

    .details-link { margin-top: 2rem; color: rgba(255,255,255,0.6); font-size: 0.85rem; cursor: pointer; text-decoration: underline; text-align: center; }
    .technical-details { margin-top: 1rem; padding: 1rem; background: rgba(0,0,0,0.3); border-radius: 8px; display: flex; justify-content: space-around; }
    .idx { color: #94a3b8; font-size: 0.85rem; }
  `]
})
export class ClassificationComponent implements OnInit {
  fournisseurs = signal<any[]>([]);
  selectedSid: number | null = null;
  volume_achat = 0;
  impact = 5;
  dependance = 5;
  startDate = '2025-01-01';
  endDate = '2026-12-31';
  loading = signal(false);
  result = signal<any>(null);
  showDetails = false;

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
        this.volume_achat = ctx.volume_achat;
        this.impact = ctx.impact_production;
        this.dependance = ctx.score_dependance;
      });
    }
  }

  analyze() {
    if (!this.selectedSid) return;
    this.loading.set(true);
    this.scService.predictClassification({
      supplier_id: this.selectedSid,
      volume_achat: this.volume_achat,
      impact_production: this.impact,
      score_dependance: this.dependance,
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
