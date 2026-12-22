import { Injectable, effect, inject, signal } from '@angular/core';

import { AuthService } from './auth.service';

@Injectable({ providedIn: 'root' })
export class BranchContextService {
  private readonly auth = inject(AuthService);
  readonly selectedBranchId = signal<string | null>(null);

  constructor() {
    effect(() => {
      const branches = this.auth.branches();
      const current = this.selectedBranchId();
      if (branches.length && (!current || !branches.some((branch) => branch.id === current))) {
        this.selectedBranchId.set(this.auth.session()?.branch_id ?? branches[0].id);
      }
      if (!branches.length) this.selectedBranchId.set(null);
    });
  }

  branchName(): string {
    const id = this.selectedBranchId();
    return this.auth.branches().find((branch) => branch.id === id)?.name ?? 'Main Branch';
  }
}
