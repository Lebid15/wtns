'use client';

import { useEffect, useState } from 'react';
import { api } from '@/lib/api';
import { useRouter } from 'next/navigation';

export default function AgentDashboard() {
  const router = useRouter();
  const [profile, setProfile] = useState<any>(null);
  const [products, setProducts] = useState<any[]>([]);
  const [orders, setOrders] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [showNewOrder, setShowNewOrder] = useState(false);
  const [selectedPackage, setSelectedPackage] = useState<any>(null);
  const [customerData, setCustomerData] = useState('');
  const [quantity, setQuantity] = useState(1);

  useEffect(() => {
    loadData();
  }, []);

  const loadData = async () => {
    try {
      const [profileData, productsData, ordersData] = await Promise.all([
        api.getAgentProfile(),
        api.getAgentProducts(),
        api.getAgentOrders(),
      ]);
      setProfile(profileData);
      setProducts(productsData);
      setOrders(ordersData.slice(0, 10));
    } catch (error) {
      console.error('Failed to load data:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleCreateOrder = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedPackage) return;

    try {
      await api.createOrder({
        package_id: selectedPackage.id,
        quantity,
        customer_data: { info: customerData },
        customer_price_local: selectedPackage.price_usd,
      });
      setShowNewOrder(false);
      setSelectedPackage(null);
      setCustomerData('');
      setQuantity(1);
      loadData();
      alert('تم إنشاء الطلب بنجاح!');
    } catch (error: any) {
      alert('فشل إنشاء الطلب: ' + error.message);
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
          onClick={() => setShowNewOrder(true)}
          className="bg-purple-600 hover:bg-purple-700 text-white px-6 py-2 rounded-lg"
        >
          طلب جديد
        </button>
      </div>

      {profile && (
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <div className="bg-white rounded-lg shadow p-6">
            <div className="text-3xl font-bold text-purple-600">${profile.balance_usd}</div>
            <div className="text-gray-600">الرصيد الحالي</div>
          </div>
          <div className="bg-white rounded-lg shadow p-6">
            <div className="text-3xl font-bold text-green-600">${profile.available_balance}</div>
            <div className="text-gray-600">الرصيد المتاح</div>
          </div>
          <div className="bg-white rounded-lg shadow p-6">
            <div className="text-3xl font-bold text-blue-600">{profile.price_group_name}</div>
            <div className="text-gray-600">المستوى</div>
          </div>
        </div>
      )}

      {showNewOrder && (
        <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center p-4 overflow-y-auto">
          <div className="bg-white rounded-lg p-6 w-full max-w-4xl my-8">
            <h3 className="text-xl font-bold mb-4">طلب جديد</h3>
            {!selectedPackage ? (
              <div className="space-y-2 max-h-96 overflow-y-auto">
                {products.map((product) => (
                  <div key={product.id} className="border rounded p-4">
                    <div className="font-bold text-lg mb-2">{product.display_name}</div>
                    <div className="grid grid-cols-1 md:grid-cols-2 gap-2">
                      {product.packages?.map((pkg: any) => (
                        <button
                          key={pkg.id}
                          onClick={() => setSelectedPackage(pkg)}
                          className="p-3 bg-purple-50 hover:bg-purple-100 rounded text-right"
                        >
                          <div className="font-bold">{pkg.display_name}</div>
                          <div className="text-sm text-gray-600">${pkg.price_usd}</div>
                        </button>
                      ))}
                    </div>
                  </div>
                ))}
              </div>
            ) : (
              <form onSubmit={handleCreateOrder} className="space-y-4">
                <div className="p-4 bg-purple-50 rounded">
                  <div className="font-bold text-lg">{selectedPackage.display_name}</div>
                  <div className="text-gray-600">${selectedPackage.price_usd}</div>
                </div>
                <div>
                  <label className="block text-sm font-medium mb-2">بيانات العميل</label>
                  <textarea
                    value={customerData}
                    onChange={(e) => setCustomerData(e.target.value)}
                    className="w-full px-4 py-2 border rounded-lg"
                    rows={3}
                    required
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium mb-2">الكمية</label>
                  <input
                    type="number"
                    value={quantity}
                    onChange={(e) => setQuantity(parseInt(e.target.value))}
                    className="w-full px-4 py-2 border rounded-lg"
                    min="1"
                    required
                  />
                </div>
                <div className="flex gap-2">
                  <button
                    type="submit"
                    className="flex-1 bg-purple-600 hover:bg-purple-700 text-white py-2 rounded-lg"
                  >
                    إنشاء الطلب
                  </button>
                  <button
                    type="button"
                    onClick={() => {
                      setShowNewOrder(false);
                      setSelectedPackage(null);
                    }}
                    className="flex-1 bg-gray-300 hover:bg-gray-400 py-2 rounded-lg"
                  >
                    إلغاء
                  </button>
                </div>
              </form>
            )}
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
                  <div className="text-sm text-gray-600">{order.order_number}</div>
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
