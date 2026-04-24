import { Component } from '@angular/core';
import { CommonModule } from '@angular/common';

@Component({
  selector: 'app-executive',
  standalone: true,
  imports: [CommonModule],
  template: `
    <div class="coming-soon">
      <div class="cs-icon">👔</div>
      <h1>Executive</h1>
      <p>Module en cours de développement. La vue synthétique direction avec KPIs clés, alertes et indicateurs stratégiques arrive prochainement.</p>
      <div class="cs-badge">Coming Soon</div>
    </div>
  `,
  styleUrl: './coming-soon.css',
})
export class ExecutiveComponent {}
