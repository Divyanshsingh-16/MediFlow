import { ageFrom, formatDate, inr, formatTime } from './format';

describe('format helpers', () => {
  it('formats INR amounts', () => {
    expect(inr('1250.50')).toContain('1,250.50');
    expect(inr(0)).toContain('0.00');
  });

  it('formats dates and times', () => {
    expect(formatDate('2026-01-05')).toContain('2026');
    expect(formatTime('09:30:00')).toMatch(/09:30|9:30/);
    expect(formatDate(null)).toBe('-');
  });

  it('computes age from date of birth', () => {
    const dob = new Date();
    dob.setFullYear(dob.getFullYear() - 30);
    expect(ageFrom(dob.toISOString().slice(0, 10))).toBe('30y');
    expect(ageFrom(null)).toBe('-');
  });
});
