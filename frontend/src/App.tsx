import { useEffect, useState } from 'react';
import './index.css';

import MapDashboard from './components/MapDashboard';

// Types for our data
interface Detection {
    bbox: number[];
    class: string;
    score: number;
}

interface Zone {
    id: string;
    points: number[][];
    status: 'free' | 'occupied';
    vehicle_type?: string;
    occupancy_details?: {
        duration: number;
        first_seen: number;
    };
    geo_points?: number[][]; // Add this
}

interface HistoryRecord {
    zone_id: string;
    start_time: number;
    end_time: number;
    duration: number;
    vehicle_type: string;
}

interface StatusResponse {
    timestamp: number;
    detections: Detection[];
    zones: Zone[];
    status: string;
}

function App() {
    const [statusData, setStatusData] = useState<StatusResponse | null>(null);
    const [historyData, setHistoryData] = useState<HistoryRecord[]>([]);
    const [connectionStatus, setConnectionStatus] = useState<string>("Connecting...");
    const [isLive, setIsLive] = useState(false);
    const [activeTab, setActiveTab] = useState<'zones' | 'history'>('zones');
    const [viewMode, setViewMode] = useState<'map' | 'street'>('map');

    // Polling Logic
    useEffect(() => {
        const interval = setInterval(async () => {
            try {
                // Fetch Status
                const res = await fetch("http://localhost:8000/status");
                const data: StatusResponse = await res.json();
                setStatusData(data);
                setConnectionStatus(data.status);
                setIsLive(true);

                // Fetch History (Only if tab active or less frequent? For simplicity, fetch all)
                if (activeTab === 'history') {
                    const resHist = await fetch("http://localhost:8000/history");
                    const hist = await resHist.json();
                    // Sort by end_time desc
                    hist.sort((a: HistoryRecord, b: HistoryRecord) => b.end_time - a.end_time);
                    setHistoryData(hist);
                }
            } catch (err) {
                console.error("Fetch error", err);
                setConnectionStatus("Offline");
                setIsLive(false);
            }
        }, 500);

        return () => clearInterval(interval);
    }, [activeTab]);

    const freeSlots = statusData?.zones?.filter(z => z.status === 'free').length || 0;
    const totalSlots = statusData?.zones?.length || 0;
    const occupancyRate = totalSlots > 0 ? Math.round(((totalSlots - freeSlots) / totalSlots) * 100) : 0;

    return (
        <div style={{
            display: 'flex',
            height: '100vh',
            width: '100%',
            overflow: 'hidden',
            fontFamily: "'Inter', sans-serif"
        }}>
            {/* Sidebar / HUD */}
            <div className="glass-panel" style={{
                width: '320px',
                padding: '24px',
                display: 'flex',
                flexDirection: 'column',
                gap: '24px',
                zIndex: 10
            }}>
                <div>
                    <h1 style={{ margin: 0, fontSize: '24px', letterSpacing: '-0.5px' }}>
                        <span className="text-gradient">SMART</span> PARKING
                    </h1>
                    <div style={{ fontSize: '12px', color: '#666', marginTop: '4px' }}>
                        SYSTEM v2.0 • LIVE MONITORING
                    </div>
                </div>

                {/* KPI Cards */}
                <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '12px' }}>
                    <div style={{ backgroundColor: 'rgba(255,255,255,0.05)', padding: '16px', borderRadius: '12px' }}>
                        <div style={{ fontSize: '12px', color: '#888' }}>AVAILABLE</div>
                        <div style={{ fontSize: '32px', fontWeight: 'bold', color: '#4ade80' }}>
                            {freeSlots}
                        </div>
                    </div>
                    <div style={{ backgroundColor: 'rgba(255,255,255,0.05)', padding: '16px', borderRadius: '12px' }}>
                        <div style={{ fontSize: '12px', color: '#888' }}>OCCUPIED</div>
                        <div style={{ fontSize: '32px', fontWeight: 'bold', color: '#f87171' }}>
                            {totalSlots - freeSlots}
                        </div>
                    </div>
                </div>

                <div style={{ backgroundColor: 'rgba(255,255,255,0.05)', padding: '16px', borderRadius: '12px' }}>
                    <div style={{ fontSize: '12px', color: '#888', marginBottom: '8px' }}>OCCUPANCY RATE</div>
                    <div style={{ width: '100%', height: '6px', background: '#333', borderRadius: '3px', overflow: 'hidden' }}>
                        <div style={{
                            width: `${occupancyRate}%`,
                            height: '100%',
                            background: `linear-gradient(90deg, #4ade80, #f87171)`,
                            transition: 'width 0.5s ease-out'
                        }} />
                    </div>
                    <div style={{ textAlign: 'right', fontSize: '12px', marginTop: '4px', color: '#ccc' }}>
                        {occupancyRate}%
                    </div>
                </div>

                {/* Tabs */}
                <div style={{ display: 'flex', gap: '8px', borderBottom: '1px solid #333', paddingBottom: '8px' }}>
                    <button
                        onClick={() => setActiveTab('zones')}
                        style={{
                            background: 'none', border: 'none', color: activeTab === 'zones' ? 'white' : '#666',
                            fontWeight: activeTab === 'zones' ? 'bold' : 'normal', cursor: 'pointer', flex: 1
                        }}>
                        Live Zones
                    </button>
                    <button
                        onClick={() => setActiveTab('history')}
                        style={{
                            background: 'none', border: 'none', color: activeTab === 'history' ? 'white' : '#666',
                            fontWeight: activeTab === 'history' ? 'bold' : 'normal', cursor: 'pointer', flex: 1
                        }}>
                        History
                    </button>
                </div>

                {/* List Content */}
                <div style={{ flex: 1, overflowY: 'auto' }}>
                    {activeTab === 'zones' ? (
                        <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
                            {statusData?.zones?.map(zone => (
                                <div key={zone.id} style={{
                                    display: 'flex',
                                    justifyContent: 'space-between',
                                    alignItems: 'center',
                                    padding: '12px',
                                    borderRadius: '8px',
                                    backgroundColor: zone.status === 'free' ? 'rgba(74, 222, 128, 0.1)' : 'rgba(248, 113, 113, 0.1)',
                                    borderLeft: `4px solid ${zone.status === 'free' ? '#4ade80' : '#f87171'}`
                                }}>
                                    <div>
                                        <div style={{ fontWeight: 500 }}>Zone {zone.id}</div>
                                        {zone.status === 'occupied' && zone.vehicle_type && (
                                            <div style={{ fontSize: '10px', color: '#aaa' }}>{zone.vehicle_type.toUpperCase()}</div>
                                        )}
                                    </div>
                                    <span style={{
                                        fontSize: '12px',
                                        padding: '2px 8px',
                                        borderRadius: '12px',
                                        backgroundColor: zone.status === 'free' ? '#4ade80' : '#f87171',
                                        color: '#000',
                                        fontWeight: 'bold'
                                    }}>
                                        {zone.status.toUpperCase()}
                                    </span>
                                </div>
                            ))}
                        </div>
                    ) : (
                        <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
                            {historyData.length === 0 && <div style={{ color: '#666', textAlign: 'center' }}>No History Yet</div>}
                            {historyData.map((rec, idx) => (
                                <div key={idx} style={{
                                    padding: '12px',
                                    borderRadius: '8px',
                                    backgroundColor: 'rgba(255, 255, 255, 0.03)',
                                    borderLeft: `4px solid #666`
                                }}>
                                    <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                                        <span style={{ fontWeight: 'bold' }}>Zone {rec.zone_id}</span>
                                        <span style={{ fontSize: '10px', color: '#999' }}>{new Date(rec.end_time * 1000).toLocaleTimeString()}</span>
                                    </div>
                                    <div style={{ fontSize: '12px', color: '#ccc', marginTop: '4px' }}>
                                        {rec.vehicle_type.toUpperCase()} • {rec.duration.toFixed(1)}s
                                    </div>
                                </div>
                            ))}
                        </div>
                    )}
                </div>

                {/* Footer Status */}
                <div style={{ marginTop: 'auto', borderTop: '1px solid #333', paddingTop: '16px' }}>
                    <div style={{ display: 'flex', alignItems: 'center', fontSize: '12px' }}>
                        <span className={`status-dot ${isLive ? 'active' : 'inactive'}`} />
                        {connectionStatus}
                    </div>
                </div>
            </div>

            {/* Main Area: Map or Video */}
            <div style={{ flex: 1, position: 'relative', backgroundColor: '#000' }}>

                {/* Map View */}
                <div style={{
                    position: 'absolute', top: 0, left: 0, width: '100%', height: '100%',
                    zIndex: viewMode === 'map' ? 5 : 1,
                    opacity: viewMode === 'map' ? 1 : 0,
                    transition: 'opacity 0.5s ease-in-out'
                }}>
                    <MapDashboard
                        zones={statusData?.zones || []}
                        onZoomInTrigger={() => setViewMode('street')}
                    />
                </div>

                {/* Street View (Video) */}
                <div style={{
                    position: 'absolute', top: 0, left: 0, width: '100%', height: '100%',
                    zIndex: viewMode === 'street' ? 5 : 1,
                    opacity: viewMode === 'street' ? 1 : 0,
                    transition: 'opacity 0.5s ease-in-out',
                    pointerEvents: viewMode === 'street' ? 'all' : 'none'
                }}>
                    <img
                        src="http://localhost:8000/video_feed"
                        alt="Live Feed"
                        style={{
                            width: '100%',
                            height: '100%',
                            objectFit: 'contain',
                            display: 'block'
                        }}
                    />

                    {/* Overlay: Back to Map */}
                    <div style={{
                        position: 'absolute',
                        top: '20px',
                        left: '20px',
                        zIndex: 100
                    }}>
                        <button
                            onClick={() => setViewMode('map')}
                            style={{
                                background: 'rgba(0,0,0,0.6)',
                                backdropFilter: 'blur(4px)',
                                color: 'white',
                                border: '1px solid rgba(255,255,255,0.2)',
                                padding: '10px 20px',
                                borderRadius: '30px',
                                cursor: 'pointer',
                                display: 'flex',
                                alignItems: 'center',
                                gap: '8px',
                                fontWeight: 'bold'
                            }}
                        >
                            ← Back to Map
                        </button>
                    </div>

                    <div style={{
                        position: 'absolute',
                        top: '20px',
                        right: '20px',
                        padding: '8px 16px',
                        background: 'rgba(0,0,0,0.6)',
                        backdropFilter: 'blur(4px)',
                        borderRadius: '20px',
                        border: '1px solid rgba(255,255,255,0.2)',
                        color: '#fff',
                        fontSize: '12px',
                        display: 'flex',
                        alignItems: 'center',
                        gap: '8px'
                    }}>
                        <span style={{ width: '8px', height: '8px', background: 'red', borderRadius: '50%', animation: 'pulse 1s infinite' }}></span>
                        LIVE STREET VIEW
                    </div>

                    <div style={{
                        position: 'absolute',
                        bottom: '20px',
                        left: '20px',
                        color: 'rgba(255,255,255,0.5)',
                        fontSize: '10px',
                        fontFamily: 'monospace'
                    }}>
                        CAM-01 | DETECTOR: YOLOv8 | LATENCY: 32ms
                    </div>
                </div>
            </div>

            <style>{`
                @keyframes pulse {
                    0% { opacity: 1; }
                    50% { opacity: 0.5; }
                    100% { opacity: 1; }
                }
            `}</style>
        </div>
    );
}

export default App;