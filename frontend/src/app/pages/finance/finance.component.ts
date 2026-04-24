import { Component } from '@angular/core';
import { CommonModule } from '@angular/common';

@Component({
  selector: 'app-finance',
  standalone: true,
  imports: [CommonModule],
  template: `
    <div class="coming-soon">
      <div class="cs-icon">📊</div>
      <h1>Finance</h1>
      <p>Module en cours de développement. Les tableaux de bord financiers, l'analyse des coûts et le suivi budgétaire seront bientôt disponibles.</p>
      <div class="cs-badge">Coming Soon</div>
    </div>
  `,
  styleUrl: './coming-soon.css',
})
export class FinanceComponent {}
