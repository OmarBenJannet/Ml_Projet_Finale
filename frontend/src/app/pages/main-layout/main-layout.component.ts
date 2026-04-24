import { Component, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { RouterModule } from '@angular/router';
import { AuthService } from '../../services/auth.service';

@Component({
  selector: 'app-main-layout',
  standalone: true,
  imports: [CommonModule, RouterModule],
  templateUrl: './main-layout.component.html',
  styleUrl: './main-layout.component.css',
})
export class MainLayoutComponent {
  supplyChainOpen = signal(false);
  pilotageOpen = signal(true);
  sidebarCollapsed = signal(false);

  constructor(public auth: AuthService) {}

  toggleSupplyChain(): void {
    this.supplyChainOpen.update((v) => !v);
  }

  togglePilotage(): void {
    this.pilotageOpen.update((v) => !v);
  }

  toggleSidebar(): void {
    this.sidebarCollapsed.update((v) => !v);
  }

  logout(): void {
    this.auth.logout();
  }
}
