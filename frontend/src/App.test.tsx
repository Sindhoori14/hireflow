import { render, screen } from '@testing-library/react';
import { BrowserRouter } from 'react-router-dom';
import { describe, expect, it } from 'vitest';
import App from './App';

describe('App landing page', () => {
  it('renders HireFlow brand and headline', () => {
    render(
      <BrowserRouter>
        <App />
      </BrowserRouter>,
    );
    expect(screen.getByText('HireFlow')).toBeInTheDocument();
    expect(screen.getByText(/transparent, bias-aware candidate matching/i)).toBeInTheDocument();
  });
});
