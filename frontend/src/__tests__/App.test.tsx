import { render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { describe, expect, it, vi } from 'vitest';
import { ThemeProvider } from '../context/ThemeContext';
import { LoginPage } from '../pages/LoginPage';
import { RegisterPage } from '../pages/RegisterPage';
import { InterviewSetupPage } from '../pages/InterviewSetupPage';
import { StatusBadge } from '../components/StatusBadge';

vi.mock('../context/AuthContext', () => ({
  useAuth: () => ({
    user: { id: 'u1', name: 'Test User', email: 'test@example.com', role: 'candidate', is_active: true, created_at: '2026-12-15T00:00:00Z' },
    loading: false,
    login: vi.fn(),
    register: vi.fn(),
    logout: vi.fn(),
  }),
}));

describe('Frontend Components', () => {
  it('renders login page with email, password, and demo fill button', () => {
    render(
      <ThemeProvider>
        <MemoryRouter>
          <LoginPage />
        </MemoryRouter>
      </ThemeProvider>
    );
    expect(screen.getByText(/Welcome back/i)).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /Sign In/i })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /Fill Seeded Demo Credentials/i })).toBeInTheDocument();
  });

  it('renders registration form inputs', () => {
    render(
      <ThemeProvider>
        <MemoryRouter>
          <RegisterPage />
        </MemoryRouter>
      </ThemeProvider>
    );
    expect(screen.getByText(/Create your account/i)).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /Create Account/i })).toBeInTheDocument();
  });

  it('renders interview setup with domain options and launch button', () => {
    render(
      <ThemeProvider>
        <MemoryRouter>
          <InterviewSetupPage />
        </MemoryRouter>
      </ThemeProvider>
    );
    expect(screen.getByText(/Configure Mock Interview/i)).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /Launch Interview Session/i })).toBeInTheDocument();
    expect(screen.getByRole('option', { name: /Machine Learning/i })).toBeInTheDocument();
  });

  it('renders StatusBadge labels cleanly', () => {
    render(<StatusBadge status="in_progress" />);
    expect(screen.getByText(/in progress/i)).toBeInTheDocument();
  });
});
