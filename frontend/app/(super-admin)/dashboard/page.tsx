'use client';

import { useEffect, useState } from 'react';
import { api } from '@/lib/api';

export default function SuperAdminDashboard() {
  const [tenants, setTenants] = useState<any[]>([]);
  const [products, setProducts] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [showCreateTenant, setShowCreateTenant] = useState(false);
  const [newTenant, setNewTenant] = useState({
    tenant_code: '',
    display_name: '',
    password: '',
  });

  useEffect(() => {
    loadData();
  }, []);

  const loadData = async () => {
    try {
      const [tenantsData, productsData] = await Promise.all([
        api.getTenants(),
        api.getGlobalProducts(),
      ]);
      setTenants(tenantsData);
      setProducts(productsData);
    } catch (error) {
      console.error('Failed to load data:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleCreateTenant = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await api.createTenant(newTenant);
      setShowCreateTenant(false);
      setNewTenant({ tenant_code: '', display_name: '', password: '' });
      loadData();
    } catch (error: any) {
      alert('فشل إنشاء المستأجر: ' + error.message);
    }
  };

  if (loading) {
    return <div className="text-center py-8">جاري التحميل...</div>;
  }

  return (
    <div className="space-y-6">
      <div className="flex justify-between items-center">
        <h2 className="text-3xl font-bold">لوحة التحكم</h2>
        <button
          onClick={() => setShowCreateTenant(true)}
          className="bg-blue-600 hover:bg-blue-700 text-white px-6 py-2 rounded-lg"
        >
          إنشاء مستأجر جديد
        </button>
      </div>

      {showCreateTenant && (
        <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center p-4">
          <div className="bg-white rounded-lg p-6 w-full max-w-md">
            <h3 className="text-xl font-bold mb-4">إنشاء مستأجر جديد</h3>
            <form onSubmit={handleCreateTenant} className="space-y-4">
              <div>
                <label className="block text-sm font-medium mb-2">كود المستأجر</label>
                <input
                  type="text"
                  value={newTenant.tenant_code}
                  onChange={(e) => setNewTenant({ ...newTenant, tenant_code: e.target.value })}
                  className="w-full px-4 py-2 border rounded-lg"
                  required
                />
              </div>
              <div>
                <label className="block text-sm font-medium mb-2">الاسم</label>
                <input
                  type="text"
                  value={newTenant.display_name}
                  onChange={(e) => setNewTenant({ ...newTenant, display_name: e.target.value })}
                  className="w-full px-4 py-2 border rounded-lg"
                  required
                />
              </div>
              <div>
                <label className="block text-sm font-medium mb-2">كلمة المرور</label>
                <input
                  type="password"
                  value={newTenant.password}
                  onChange={(e) => setNewTenant({ ...newTenant, password: e.target.value })}
                  className="w-full px-4 py-2 border rounded-lg"
                  required
                />
              </div>
              <div className="flex gap-2">
                <button
                  type="submit"
                  className="flex-1 bg-blue-600 hover:bg-blue-700 text-white py-2 rounded-lg"
                >
                  إنشاء
                </button>
                <button
                  type="button"
                  onClick={() => setShowCreateTenant(false)}
                  className="flex-1 bg-gray-300 hover:bg-gray-400 py-2 rounded-lg"
                >
                  إلغاء
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <div className="bg-white rounded-lg shadow p-6">
          <h3 className="text-xl font-bold mb-4">المستأجرون ({tenants.length})</h3>
          <div className="space-y-2">
            {tenants.map((tenant) => (
              <div key={tenant.id} className="p-3 bg-gray-50 rounded">
                <div className="font-bold">{tenant.display_name}</div>
                <div className="text-sm text-gray-600">{tenant.tenant_code}</div>
              </div>
            ))}
          </div>
        </div>

        <div className="bg-white rounded-lg shadow p-6">
          <h3 className="text-xl font-bold mb-4">المنتجات العالمية ({products.length})</h3>
          <div className="space-y-2">
            {products.map((product) => (
              <div key={product.id} className="p-3 bg-gray-50 rounded">
                <div className="font-bold">{product.display_name}</div>
                <div className="text-sm text-gray-600">{product.packages_count} حزمة</div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
