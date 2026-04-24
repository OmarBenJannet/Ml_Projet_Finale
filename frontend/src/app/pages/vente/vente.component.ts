import { Component } from '@angular/core';
import { CommonModule } from '@angular/common';

@Component({
  selector: 'app-vente',
  standalone: true,
  imports: [CommonModule],
  template: `
    <div class="coming-soon">
      <div class="cs-icon">💰</div>
      <h1>Vente</h1>
      <p>Module en cours de développement. L'analyse des performances commerciales, les tendances et la segmentation clients arrivent bientôt.</p>
      <div class="cs-badge">Coming Soon</div>
    </div>
  `,
  styleUrl: './coming-soon.css',
})
export class VenteComponent {}
