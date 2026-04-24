import { Component, OnInit, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { SupplyChainService } from '../../../services/supply-chain.service';
import { HttpClient } from '@angular/common/http';

@Component({
  selector: 'app-clustering',
  standalone: true,
  imports: [CommonModule, FormsModule],
  template: `
    <div class="module-header">
      <h1>Positionnement du Fournisseur</h1>
      <p>Où se situe ce fournisseur par rapport aux autres ?</p>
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
            <label>Volume total (TND)</label>
            <input type="number" [(ngModel)]="volume">
          </div>
          <div class="form-group">
            <label>Fréquence (Nb Commandes)</label>
            <input type="number" [(ngModel)]="frequence">
          </div>
          <div class="form-group">
            <label>Panier Moyen (TND)</label>
            <input type="number" [(ngModel)]="panier">
          </div>
        </div>

        <button class="btn-primary" (click)="analyze()" [disabled]="!selectedSid || loading()">
          {{ loading() ? 'Analyse IA...' : 'Voir le Profil' }}
        </button>
      </div>

      <div *ngIf="result()" class="results-panel">
        <div class="profile-card">
          <div class="profile-label">PROFIL IDENTIFIÉ</div>
          <div class="profile-value" [style.color]="result().selected_point?.color">{{ result().selected_point?.segment }}</div>
          <div class="profile-sub">Analyse basée sur le volume, la fréquence et le panier moyen sur la période choisie.</div>
        </div>
        
        <div class="strategy-box">
          <h3>Stratégie recommandée :</h3>
          <p [ngSwitch]="result().selected_point?.segment">
            <span *ngSwitchCase="'Partenaires Stratégiques (Gros Volume)'">
              <strong>SURVEILLANCE HAUTE :</strong> Ce fournisseur est un pilier. Un contrat long terme est indispensable.
            </span>
            <span *ngSwitchCase="'Fournisseurs Importants'">
              <strong>RELATION DE CONFIANCE :</strong> Fournisseur clé. Gardez une communication régulière.
            </span>
            <span *ngSwitchCase="'Fournisseurs Réguliers (Flux Principal)'">
              <strong>GESTION STANDARD :</strong> Optimisez les prix et automatisez les commandes.
            </span>
            <span *ngSwitchCase="'Fournisseurs Secondaires (Petit Volume)'">
              <strong>ACHATS PONCTUELS :</strong> Pas de risque majeur. Gérez-le de façon simplifiée.
            </span>
            <span *ngSwitchDefault>
              Suivre les indicateurs de performance habituels.
            </span>
          </p>
        </div>

        <div class="confidence-meter">
          <div class="conf-label">
            <span>Indice de Cohérence Profil</span>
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
      text-align: center;
    }
    .profile-card { margin-bottom: 2.5rem; }
    .profile-label { color: #94a3b8; font-weight: 700; font-size: 0.85rem; margin-bottom: 0.5rem; letter-spacing: 2px; }
    .profile-value { font-size: 2.5rem; font-weight: 900; margin-bottom: 0.5rem; }
    .profile-sub { color: #64748b; font-size: 0.9rem; font-style: italic; }
    
    .strategy-box { background: rgba(255,255,255,0.03); padding: 1.5rem; border-radius: 12px; border-left: 5px solid #fbbf24; text-align: left; }
    .strategy-box h3 { font-size: 1rem; color: #fbbf24; margin-bottom: 0.75rem; }
    .strategy-box p { margin: 0; color: #e2e8f0; font-size: 1.1rem; line-height: 1.6; }
    .strategy-box strong { color: #fff; }
  `]
})
export class ClusteringComponent implements OnInit {
  fournisseurs = signal<any[]>([]);
  selectedSid: number | null = null;
  startDate = '2025-01-01';
  endDate = '2026-12-31';
  volume = 0;
  frequence = 0;
  panier = 0;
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
        this.volume = ctx.volume_achat || 0;
        this.frequence = ctx.frequence_commandes || 0;
        this.panier = ctx.panier_moyen || 0;
      });
    }
  }

  analyze() {
    if (!this.selectedSid) return;
    this.loading.set(true);
    this.scService.getSegmentationChart({
      supplier_id: Number(this.selectedSid),
      montant_total_achat: this.volume,
      frequence_commandes: this.frequence,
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
