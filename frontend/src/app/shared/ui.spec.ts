import { TestBed } from '@angular/core/testing';

import { StatusBadge } from './ui';

describe('StatusBadge', () => {
  it('renders a green tone for paid invoices', () => {
    const fixture = TestBed.createComponent(StatusBadge);
    fixture.componentRef.setInput('status', 'paid');
    fixture.detectChanges();
    const span = fixture.nativeElement.querySelector('span') as HTMLSpanElement;
    expect(span.textContent).toContain('paid');
    expect(span.className).toContain('emerald');
  });

  it('renders a red tone for cancelled records', () => {
    const fixture = TestBed.createComponent(StatusBadge);
    fixture.componentRef.setInput('status', 'cancelled');
    fixture.detectChanges();
    const span = fixture.nativeElement.querySelector('span') as HTMLSpanElement;
    expect(span.className).toContain('rose');
  });
});
