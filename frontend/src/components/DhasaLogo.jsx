import React from 'react';

export default function DhasaLogo({ className = 'h-10 w-auto', alt = 'DHASA AI Official Logo' }) {
  return (
    <img
      src="/dhasa-logo.jpg"
      alt={alt}
      className={`object-contain rounded-lg select-none ${className}`}
      style={{ aspectRatio: 'auto' }}
    />
  );
}
