'use client';

import { useEffect, useState } from 'react';
import { api } from '@/lib/api';
import Link from 'next/link';

export default function TenantDashboard() {
  const [agents, setAgents] = useState<any[]>([]);
  const [products, setProducts] = useState<any[]>([]);
  const [deposits, setDeposits] = useState<any[]>([]);
  const [orders, setOrders] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    loadData();
  }, []);

  const loadData = async () => {
    try {
      const [agentsData, productsData, depositsData, ordersData] = await Promise.all([
        api.getAgents(),
        api.getProducts(),
        api.getDepositRequests(),
        api.getOrders(),
      ]);
      setAgents(agentsData);
      setProducts(productsData);
      setDeposits(depositsData.filter((d: any) => d.status === 'pending'));
      setOrders(ordersData.slice(0, 10));
    } catch (error) {
      console.error('Failed to load data:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleApproveDeposit = async (id: number) => {
    try {
      await api.approveDeposit(id);
      loadData();
    } catch (error: any) {
      alert('فشل الموافقة: ' + error.message);
    }
  };

  const handleRejectDeposit = async (id: number) => {
    try {
      await api.rejectDeposit(id);
      loadData();
    } catch (error: any) {
      alert('فشل الرفض: ' + error.message);
    }
  };

  if (loading) {
    return <div className="text-center py-8">جاري التحميل...</div>;
  }

  return (
    <div className="space-y-6">
      <h2 className="text-3xl font-bold">لوحة التحكم</h2>

      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <div className="bg-white rounded-lg shadow p-6">
          <div className="text-3xl font-bold text-green-600">{agents.length}</div>
          <div className="text-gray-600">الوكلاء</div>
        </div>
        <div className="bg-white rounded-lg shadow p-6">
          <div className="text-3xl font-bold text-blue-600">{products.length}</div>
          <div className="text-gray-600">المنتجات</div>
        </div>
        <div className="bg-white rounded-lg shadow p-6">
          <div className="text-3xl font-bold text-yellow-600">{deposits.length}</div>
          <div className="text-gray-600">طلبات الإيداع</div>
        </div>
        <div className="bg-white rounded-lg shadow p-6">
          <div className="text-3xl font-bold text-purple-600">{orders.length}</div>
          <div className="text-gray-600">الطلبات</div>
        </div>
      </div>

      {deposits.length > 0 && (
        <div className="bg-white rounded-lg shadow p-6">
          <h3 className="text-xl font-bold mb-4">طلبات الإيداع المعلقة</h3>
          <div className="space-y-2">
            {deposits.map((deposit) => (
              <div key={deposit.id} className="p-4 bg-gray-50 rounded flex justify-between items-center">
                <div>
                  <div className="font-bold">{deposit.agent_name}</div>
                  <div className="text-sm text-gray-600">
                    {deposit.amount_local} {deposit.currency_code} = ${deposit.amount_usd}
                  </div>
                </div>
                <div className="flex gap-2">
                  <button
                    onClick={() => handleApproveDeposit(deposit.id)}
                    className="bg-green-600 hover:bg-green-700 text-white px-4 py-2 rounded"
                  >
                    موافقة
                  </button>
                  <button
                    onClick={() => handleRejectDeposit(deposit.id)}
                    className="bg-red-600 hover:bg-red-700 text-white px-4 py-2 rounded"
                  >
                    رفض
                  </button>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      <div className="bg-white rounded-lg shadow p-6">
        <h3 className="text-xl font-bold mb-4">آخر الطلبات</h3>
        <div className="space-y-2">
          {orders.map((order) => (
            <div key={order.id} className="p-3 bg-gray-50 rounded">
              <div className="flex justify-between">
                <div>
                  <div className="font-bold">{order.package_name}</div>
                  <div className="text-sm text-gray-600">{order.agent_name}</div>
                </div>
                <div className="text-left">
                  <div className="font-bold">${order.price_usd}</div>
                  <div className={`text-sm ${
                    order.status === 'completed' ? 'text-green-600' :
                    order.status === 'failed' ? 'text-red-600' :
                    'text-yellow-600'
                  }`}>
                    {order.status}
                  </div>
                </div>
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
