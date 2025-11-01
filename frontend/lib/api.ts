const API_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

interface LoginResponse {
  access: string;
  refresh: string;
  user: any;
}

export class ApiClient {
  private token: string | null = null;

  constructor() {
    if (typeof window !== 'undefined') {
      this.token = localStorage.getItem('token');
    }
  }

  setToken(token: string) {
    this.token = token;
    if (typeof window !== 'undefined') {
      localStorage.setItem('token', token);
    }
  }

  clearToken() {
    this.token = null;
    if (typeof window !== 'undefined') {
      localStorage.removeItem('token');
    }
  }

  private async request(endpoint: string, options: RequestInit = {}) {
    const headers: HeadersInit = {
      'Content-Type': 'application/json',
      ...options.headers,
    };

    if (this.token) {
      headers['Authorization'] = `Bearer ${this.token}`;
    }

    const response = await fetch(`${API_URL}${endpoint}`, {
      ...options,
      headers,
    });

    if (!response.ok) {
      const error = await response.json().catch(() => ({ detail: 'Request failed' }));
      throw new Error(error.detail || 'Request failed');
    }

    return response.json();
  }

  async get(endpoint: string) {
    return this.request(endpoint, { method: 'GET' });
  }

  async post(endpoint: string, data: any) {
    return this.request(endpoint, {
      method: 'POST',
      body: JSON.stringify(data),
    });
  }

  async put(endpoint: string, data: any) {
    return this.request(endpoint, {
      method: 'PUT',
      body: JSON.stringify(data),
    });
  }

  async delete(endpoint: string) {
    return this.request(endpoint, { method: 'DELETE' });
  }

  async superAdminLogin(email: string, password: string): Promise<LoginResponse> {
    return this.post('/api/super-admin/auth/login', { email, password });
  }

  async getTenants() {
    return this.get('/api/super-admin/tenants/');
  }

  async createTenant(data: any) {
    return this.post('/api/super-admin/tenants/', data);
  }

  async getGlobalProducts() {
    return this.get('/api/super-admin/global-products/');
  }

  async createGlobalProduct(data: any) {
    return this.post('/api/super-admin/global-products/', data);
  }

  async tenantLogin(tenant_code: string, password: string): Promise<LoginResponse> {
    return this.post('/api/tenant/auth/login', { tenant_code, password });
  }

  async getAgents() {
    return this.get('/api/tenant/agents/');
  }

  async createAgent(data: any) {
    return this.post('/api/tenant/agents/', data);
  }

  async getProducts() {
    return this.get('/api/tenant/products/');
  }

  async getGlobalLibrary() {
    return this.get('/api/tenant/library/products');
  }

  async importProduct(global_product_id: number) {
    return this.post('/api/tenant/library/import', { global_product_id });
  }

  async getDepositRequests() {
    return this.get('/api/tenant/deposit-requests/');
  }

  async approveDeposit(id: number) {
    return this.post(`/api/tenant/deposit-requests/${id}/approve/`, {});
  }

  async rejectDeposit(id: number) {
    return this.post(`/api/tenant/deposit-requests/${id}/reject/`, {});
  }

  async getOrders() {
    return this.get('/api/tenant/orders/');
  }

  async agentLogin(tenant_code: string, email: string, password: string): Promise<LoginResponse> {
    return this.post('/api/agent/auth/login', { tenant_code, email, password });
  }

  async getAgentProfile() {
    return this.get('/api/agent/profile');
  }

  async getAgentProducts() {
    return this.get('/api/agent/products/');
  }

  async createOrder(data: any) {
    return this.post('/api/agent/orders/', data);
  }

  async getAgentOrders() {
    return this.get('/api/agent/orders/');
  }

  async createDepositRequest(data: any) {
    return this.post('/api/agent/deposit-requests/', data);
  }

  async getTransactions() {
    return this.get('/api/agent/transactions/');
  }
}

export const api = new ApiClient();
