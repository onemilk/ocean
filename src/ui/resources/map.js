// Pacific Ocean Monitor — Leaflet Map Layer Logic

// --- Base map ---
var map = L.map('map', {
    center: [0, -160],
    zoom: 3,
    minZoom: 2,
    maxZoom: 10,
    worldCopyJump: true,
});

// Base tile layer (OpenStreetMap with offline fallback)
L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
    attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> | NOAA OISSTv2',
    maxZoom: 10,
    errorTileUrl: 'data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNkYAAAAAYAAjCB0C8AAAAASUVORK5CYII=',
}).addTo(map);

// --- SST heatmap layer ---
var sstLayer = L.heatLayer([], {
    radius: 25,
    blur: 15,
    maxZoom: 10,
    gradient: {
        0.0: '#0000ff',
        0.25: '#00ffff',
        0.5: '#00ff00',
        0.75: '#ffff00',
        1.0: '#ff0000',
    },
});

// --- Storm track layer ---
var stormLayer = L.layerGroup();

// --- Storm cone of uncertainty layer ---
var stormConeLayer = L.layerGroup();

// --- ENSO marker layer ---
var ensoMarkerLayer = L.layerGroup();

// --- Anomaly contour layer (simplified as heatmap) ---
var anomalyLayer = L.heatLayer([], {
    radius: 20,
    blur: 12,
    maxZoom: 10,
    gradient: {
        0.0: '#0000ff',
        0.25: '#00ffff',
        0.5: '#ffffff',
        0.75: '#ffff00',
        1.0: '#ff0000',
    },
});

// Layer name → object mapping for Python bridge
var layerMap = {
    "sst": sstLayer,
    "enso": ensoMarkerLayer,
    "storm": stormLayer,
    "cone": stormConeLayer,
    "anomaly": anomalyLayer,
};

// Layer control
var overlayLayers = {
    "海温 SST": sstLayer,
    "温度距平": anomalyLayer,
    "风暴路径": stormLayer,
    "概率扇形": stormConeLayer,
    "ENSO 标注": ensoMarkerLayer,
};
L.control.layers(null, overlayLayers, {position: 'topright'}).addTo(map);
sstLayer.addTo(map);

// --- SST color legend ---
var legend = L.control({position: 'bottomright'});
legend.onAdd = function() {
    var div = L.DomUtil.create('div', 'sst-legend');
    div.innerHTML = '<b>海温 (°C)</b><br>' +
        '<span style="color:#ff0000">████</span> ≥30<br>' +
        '<span style="color:#ffff00">████</span> 25-30<br>' +
        '<span style="color:#00ff00">████</span> 20-25<br>' +
        '<span style="color:#00ffff">████</span> 15-20<br>' +
        '<span style="color:#0000ff">████</span> ≤15';
    return div;
};
legend.addTo(map);

// --- Python ↔ JavaScript Bridge ---
var bridge = null;

new QWebChannel(qt.webChannelTransport, function(channel) {
    bridge = channel.objects.bridge;

    // SST heatmap update
    bridge.update_sst.connect(function(json_data) {
        var data = JSON.parse(json_data);
        var points = [];
        for (var i = 0; i < data.lats.length; i++) {
            for (var j = 0; j < data.lons.length; j++) {
                var val = data.values[i][j];
                if (val === null || isNaN(val)) continue;
                var intensity = (val - data.min_val) / (data.max_val - data.min_val);
                intensity = Math.max(0, Math.min(1, intensity));
                points.push([data.lats[i], data.lons[j], intensity]);
            }
        }
        sstLayer.setLatLngs(points);
    });

    // SST anomaly update
    bridge.update_anomaly.connect(function(json_data) {
        var data = JSON.parse(json_data);
        var points = [];
        for (var i = 0; i < data.lats.length; i++) {
            for (var j = 0; j < data.lons.length; j++) {
                var val = data.values[i][j];
                if (val === null || isNaN(val)) continue;
                // Map anomaly range [-3, 3] to [0, 1]
                var intensity = (val + 3) / 6;
                intensity = Math.max(0, Math.min(1, intensity));
                points.push([data.lats[i], data.lons[j], intensity]);
            }
        }
        anomalyLayer.setLatLngs(points);
    });

    // Storm track update
    bridge.update_storm_track.connect(function(json_data) {
        var data = JSON.parse(json_data);
        stormLayer.clearLayers();
        if (!data.points || data.points.length === 0) return;

        var coords = data.points.map(function(p) { return [p.lat, p.lon]; });
        var color = data.color || '#ff6600';

        // Draw path line
        L.polyline(coords, {color: color, weight: 3, opacity: 0.8}).addTo(stormLayer);

        // Draw track points with popups
        coords.forEach(function(p, idx) {
            var marker = L.circleMarker(p, {
                radius: 5,
                color: color,
                fillColor: color,
                fillOpacity: 0.8,
            });
            if (data.labels && data.labels[idx]) {
                marker.bindPopup(data.name + '<br>' + data.labels[idx]);
            }
            marker.addTo(stormLayer);
        });
    });

    // Storm cone update
    bridge.update_storm_cone.connect(function(json_data) {
        var data = JSON.parse(json_data);
        stormConeLayer.clearLayers();
        if (!data.centers) return;

        for (var i = 0; i < data.centers.length; i++) {
            L.circle([data.centers[i].lat, data.centers[i].lon], {
                radius: data.radii[i] * 1000,
                color: '#ff9900',
                fillColor: '#ff9900',
                fillOpacity: 0.1,
                weight: 1,
            }).addTo(stormConeLayer);
        }
    });

    // ENSO markers update
    bridge.update_enso_markers.connect(function(json_data) {
        var data = JSON.parse(json_data);
        ensoMarkerLayer.clearLayers();
        if (!data.markers) return;

        data.markers.forEach(function(m) {
            var marker = L.circleMarker([m.lat, m.lon], {
                radius: m.radius || 8,
                color: m.color || '#e74c3c',
                fillColor: m.color || '#e74c3c',
                fillOpacity: 0.6,
                weight: 2,
            });
            if (m.label) {
                marker.bindPopup(
                    '<div class="enso-marker-popup"><b>' + m.label + '</b><br>' +
                    (m.detail || '') + '</div>'
                );
            }
            marker.addTo(ensoMarkerLayer);
        });
    });

    // Offline badge toggle
    bridge.show_offline_badge.connect(function(show) {
        var badge = document.getElementById('offline-badge');
        if (badge) {
            badge.style.display = show ? 'block' : 'none';
        }
    });

    // Layer visibility control from Python
    bridge.set_layer_visible.connect(function(layer_name, visible) {
        var layer = layerMap[layer_name];
        if (!layer) return;
        if (visible) {
            map.addLayer(layer);
        } else {
            map.removeLayer(layer);
        }
    });

    // Map fly-to (center + zoom)
    bridge.fly_to.connect(function(lat, lon, zoom) {
        map.flyTo([lat, lon], zoom || map.getZoom(), {duration: 0.8});
    });
});