import { Injectable } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { map, Observable } from 'rxjs';

@Injectable({ providedIn: 'root' })
export class SupplyChainService {
  private apiUrl = '/api/pilotage';

  constructor(private http: HttpClient) {}

  getFournisseurs(query: string = ''): Observable<{ matches: any[], error: any }> {
    const url = query
      ? `/api/pilotage/fournisseurs?q=${encodeURIComponent(query)}`
      : '/api/pilotage/fournisseurs';

    return this.http.get<any>(url).pipe(
      map(res => {
        const rawItems = Array.isArray(res?.matches)
          ? res.matches
          : Array.isArray(res?.items)
            ? res.items
            : [];

        return {
          matches: rawItems.map((item: any) => ({
            id_fournisseur: item.id_fournisseur ?? item.id,
            nom_fournisseur: item.nom_fournisseur ?? item.nom,
          })),
          error: res?.error ?? null,
        };
      })
    );
  }

  predictClassification(data: {
    supplier_id: number,
    volume_achat?: number,
    impact_production?: number,
    score_dependance?: number,
    date_debut?: string,
    date_fin?: string
  }): Observable<any> {
    return this.http.post(`${this.apiUrl}/criticite`, data);
  }

  predictRegression(data: {
    supplier_id: number,
    volume_factor?: number,
    quantites_prevues?: number,
    delai_paiement?: number,
    panier_moyen?: number,
    date_debut?: string,
    date_fin?: string
  }): Observable<any> {
    return this.http.post(`${this.apiUrl}/couts/predict`, data);
  }

  getFluxChart(sid: number, start?: string, end?: string, factor: number = 1.0): Observable<any> {
    return this.http.get<any>(`/api/pilotage/flux/chart?supplier_id=${sid}&date_debut=${start || ''}&date_fin=${end || ''}&adjustment_factor=${factor}`);
  }

  getSegmentationChart(data: {
    supplier_id: number,
    montant_total_achat?: number,
    frequence_commandes?: number,
    panier_moyen?: number,
    date_debut?: string,
    date_fin?: string
  }): Observable<any> {
    return this.http.post<any>(`${this.apiUrl}/segmentation/chart`, data);
  }
}
