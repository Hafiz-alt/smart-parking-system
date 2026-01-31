import React from 'react';
import { MapContainer, TileLayer, Polygon, useMapEvents, Tooltip } from 'react-leaflet';
import 'leaflet/dist/leaflet.css';
import 'leaflet-defaulticon-compatibility';
import 'leaflet-defaulticon-compatibility/dist/leaflet-defaulticon-compatibility.css';
import { LatLngExpression } from 'leaflet';

interface Zone {
    id: string;
    status: 'free' | 'occupied';
    geo_points?: number[][];
    vehicle_type?: string;
}

interface MapDashboardProps {
    zones: Zone[];
    onZoomInTrigger: () => void;
}

// Kochi coordinates
const CENTER: [number, number] = [9.9790, 76.2760];

function ZoomHandler({ onZoomInTrigger }: { onZoomInTrigger: () => void }) {
    useMapEvents({
        zoomend: (e) => {
            if (e.target.getZoom() >= 17) {
                onZoomInTrigger();
            }
        },
    });
    return null;
}

const MapDashboard: React.FC<MapDashboardProps> = ({ zones, onZoomInTrigger }) => {

    return (
        <div className="map-container" style={{ height: '100%', width: '100%', position: 'relative' }}>
            <MapContainer
                center={CENTER}
                zoom={19}
                scrollWheelZoom={true}
                style={{ height: '100%', width: '100%', background: '#111' }}
            >
                {/* Dark matter tiles for realistic/premium look */}
                <TileLayer
                    url="https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png"
                    attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors &copy; <a href="https://carto.com/attributions">CARTO</a>'
                />

                {zones.map((zone) => {
                    if (!zone.geo_points) return null;

                    const color = zone.status === 'free' ? '#4ade80' : '#f87171';

                    // Cast to unknown then to LatLngExpression to satisfy TS without changing data structure
                    const positions = zone.geo_points as unknown as LatLngExpression[];

                    return (
                        <Polygon
                            key={zone.id}
                            positions={positions}
                            pathOptions={{
                                color: color,
                                fillColor: color,
                                fillOpacity: 0.6,
                                weight: 2
                            }}
                        >
                            <Tooltip
                                direction="center"
                                offset={[0, 0]}
                                opacity={1}
                                permanent
                                className="zone-tooltip"
                            >
                                <span>{zone.id}</span>
                            </Tooltip>
                        </Polygon>
                    );
                })}

                <ZoomHandler onZoomInTrigger={onZoomInTrigger} />
            </MapContainer>

            <div style={{
                position: 'absolute',
                top: 20,
                right: 20,
                zIndex: 1000,
                background: 'rgba(0,0,0,0.7)',
                padding: '8px 12px',
                borderRadius: '8px',
                color: '#fff',
                fontSize: '12px',
                border: '1px solid rgba(255,255,255,0.2)'
            }}>
                <div style={{ fontWeight: 'bold' }}>MAP VIEW</div>
                <div style={{ opacity: 0.7 }}>Zoom in (17+) for Live Cam</div>
            </div>
        </div>
    );
};

export default MapDashboard;
