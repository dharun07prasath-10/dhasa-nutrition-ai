import React, { createContext, useContext, useState, useEffect } from 'react';
import { api } from '../services/api';

const AuthContext = createContext();

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const token = localStorage.getItem('ai_fitness_token');
    if (!token) {
      setLoading(false);
      return;
    }

    api
      .getProfile()
      .then((userData) => {
        setUser(userData);
      })
      .catch(() => {
        localStorage.removeItem('ai_fitness_token');
        setUser(null);
      })
      .finally(() => {
        setLoading(false);
      });
  }, []);

  const login = async (email, password) => {
    const data = await api.login({ email, password });
    localStorage.setItem('ai_fitness_token', data.access_token);
    setUser(data.user);
    return data;
  };

  const signup = async ({ full_name, email, password }) => {
    const data = await api.signup({ full_name, email, password });
    localStorage.setItem('ai_fitness_token', data.access_token);
    setUser(data.user);
    return data;
  };

  const logout = async () => {
    try {
      await api.logout();
    } catch {
      // Proceed with local token cleanup even if backend is unreachable
    }
    localStorage.removeItem('ai_fitness_token');
    setUser(null);
  };

  const updateUser = (newUserData) => {
    setUser(newUserData);
  };

  return (
    <AuthContext.Provider value={{ user, loading, login, signup, register: signup, logout, updateUser }}>
      {children}
    </AuthContext.Provider>
  );
}

export const useAuth = () => useContext(AuthContext);
