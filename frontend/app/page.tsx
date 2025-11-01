export default function Home() {
  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-500 via-purple-500 to-green-500 flex items-center justify-center p-4">
      <div className="bg-white rounded-lg shadow-2xl p-8 max-w-2xl w-full">
        <h1 className="text-4xl font-bold text-center mb-8">WTN Platform</h1>
        <div className="space-y-4">
          <a
            href="/super-admin/login"
            className="block w-full bg-blue-600 hover:bg-blue-700 text-white text-center font-bold py-4 rounded-lg transition"
          >
            Super Admin Portal
          </a>
          <a
            href="/tenant/login"
            className="block w-full bg-green-600 hover:bg-green-700 text-white text-center font-bold py-4 rounded-lg transition"
          >
            Tenant Portal
          </a>
          <a
            href="/agent/login"
            className="block w-full bg-purple-600 hover:bg-purple-700 text-white text-center font-bold py-4 rounded-lg transition"
          >
            Agent Portal
          </a>
        </div>
      </div>
    </div>
  );
}
