// Pacific Ocean Monitor — ECharts Dashboard Logic

// --- Init chart instances ---
var chartSST = echarts.init(document.getElementById('chart-sst'));
var chartNino = echarts.init(document.getElementById('chart-nino'));
var chartSOI = echarts.init(document.getElementById('chart-soi'));
var chartStorm = echarts.init(document.getElementById('chart-storm'));

// Hide loading overlay once charts are initialized
var loadingEl = document.getElementById('loading');
if (loadingEl) loadingEl.style.display = 'none';

// --- Shared dark theme defaults ---
var textColor = '#aaa';
var titleColor = '#eee';
var gridLineColor = '#333';
var axisCommon = {
    axisLine: { lineStyle: { color: '#444' } },
    axisTick: { lineStyle: { color: '#444' } },
    splitLine: { lineStyle: { color: gridLineColor } },
    axisLabel: { color: textColor, fontSize: 11 },
};

// --- Default empty options ---
var emptyOption = {
    title: { text: '等待数据...', left: 'center', top: 'center',
        textStyle: { color: '#555', fontSize: 14 } },
    backgroundColor: 'transparent',
};

chartSST.setOption(emptyOption);
chartNino.setOption(emptyOption);
chartSOI.setOption(emptyOption);
chartStorm.setOption(emptyOption);

// --- Python ↔ JavaScript Bridge ---
var bridge = null;

new QWebChannel(qt.webChannelTransport, function(channel) {
    bridge = channel.objects.dashboard_bridge;

    // ---- SST Anomaly Chart ----
    bridge.update_sst_chart.connect(function(json_data) {
        var data = JSON.parse(json_data);
        if (!data.dates || data.dates.length === 0) return;

        chartSST.setOption({
            title: {
                text: '太平洋海温距平趋势',
                left: 'center',
                textStyle: { color: titleColor, fontSize: 14 },
                top: 5,
            },
            tooltip: {
                trigger: 'axis',
                formatter: function(params) {
                    return params[0].axisValue + '<br/>距平: <b>' +
                        params[0].value.toFixed(2) + '°C</b>';
                },
            },
            xAxis: {
                type: 'category', data: data.dates,
                axisLabel: { color: textColor, fontSize: 11 },
            },
            yAxis: {
                type: 'value', name: '距平 (°C)',
                nameTextStyle: { color: textColor },
                axisLabel: { color: textColor },
                splitLine: { lineStyle: { color: gridLineColor } },
            },
            series: [{
                data: data.anomalies,
                type: 'line', smooth: true,
                symbol: 'circle', symbolSize: 6,
                areaStyle: {
                    color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
                        {offset: 0, color: 'rgba(255,107,107,0.35)'},
                        {offset: 1, color: 'rgba(100,100,255,0.05)'},
                    ]),
                },
                lineStyle: { color: '#ff6b6b', width: 2 },
                itemStyle: { color: '#ff6b6b' },
                markLine: {
                    silent: true,
                    data: [{ yAxis: 0, lineStyle: { color: '#555', type: 'dashed' } }],
                    label: { formatter: '0°C', color: '#555', fontSize: 10 },
                },
            }],
            grid: { top: 45, right: 20, bottom: 30, left: 55 },
            backgroundColor: 'transparent',
        }, true);
    });

    // ---- Niño Indices Chart ----
    bridge.update_nino_chart.connect(function(json_data) {
        var data = JSON.parse(json_data);
        if (!data.dates || data.dates.length === 0) return;

        var series = [];
        var colors = { nino34: '#ff6b6b', nino3: '#ffa502', nino4: '#7bed9f', nino12: '#70a1ff' };
        var widths = { nino34: 2.5, nino3: 1.5, nino4: 1.5, nino12: 1 };
        var names = { nino34: 'Niño 3.4', nino3: 'Niño 3', nino4: 'Niño 4', nino12: 'Niño 1+2' };

        ['nino34', 'nino3', 'nino4', 'nino12'].forEach(function(key) {
            if (data[key] && data[key].length > 0) {
                series.push({
                    name: names[key],
                    type: 'line',
                    data: data[key],
                    lineStyle: { width: widths[key], color: colors[key] },
                    itemStyle: { color: colors[key] },
                    symbol: 'none',
                });
            }
        });

        chartNino.setOption({
            title: {
                text: 'Niño 指数监测',
                left: 'center',
                textStyle: { color: titleColor, fontSize: 14 },
                top: 5,
            },
            tooltip: { trigger: 'axis' },
            legend: {
                data: series.map(function(s) { return s.name; }),
                textStyle: { color: textColor, fontSize: 11 },
                top: 25,
            },
            xAxis: {
                type: 'category', data: data.dates,
                axisLabel: { color: textColor, fontSize: 11 },
            },
            yAxis: {
                type: 'value', name: 'SST 距平 (°C)',
                nameTextStyle: { color: textColor },
                axisLabel: { color: textColor },
                splitLine: { lineStyle: { color: gridLineColor } },
            },
            series: series,
            grid: { top: 55, right: 20, bottom: 30, left: 55 },
            backgroundColor: 'transparent',
        }, true);
    });

    // ---- SOI Chart ----
    bridge.update_soi_chart.connect(function(json_data) {
        var data = JSON.parse(json_data);
        if (!data.dates || data.dates.length === 0) return;

        chartSOI.setOption({
            title: {
                text: '南方涛动指数 (SOI)',
                left: 'center',
                textStyle: { color: titleColor, fontSize: 14 },
                top: 5,
            },
            tooltip: {
                trigger: 'axis',
                formatter: function(params) {
                    var v = params[0].value;
                    return params[0].axisValue + '<br/>SOI: <b>' + v.toFixed(1) + '</b>' +
                        (v >= 0 ? ' (拉尼娜倾向)' : ' (厄尔尼诺倾向)');
                },
            },
            xAxis: {
                type: 'category', data: data.dates,
                axisLabel: { color: textColor, fontSize: 11 },
            },
            yAxis: {
                type: 'value', name: 'SOI',
                nameTextStyle: { color: textColor },
                axisLabel: { color: textColor },
                splitLine: { lineStyle: { color: gridLineColor } },
            },
            series: [{
                data: data.soi_values,
                type: 'bar',
                itemStyle: {
                    color: function(params) {
                        return params.value >= 0 ? '#7bed9f' : '#ff6b6b';
                    },
                },
                emphasis: {
                    itemStyle: { color: '#ffa502' },
                },
            }],
            grid: { top: 45, right: 20, bottom: 30, left: 55 },
            backgroundColor: 'transparent',
        }, true);
    });

    // ---- Storm Intensity Chart ----
    bridge.update_storm_chart.connect(function(json_data) {
        var data = JSON.parse(json_data);
        if (!data.times || data.times.length === 0) return;

        chartStorm.setOption({
            title: {
                text: '热带气旋强度变化',
                left: 'center',
                textStyle: { color: titleColor, fontSize: 14 },
                top: 5,
            },
            tooltip: { trigger: 'axis' },
            legend: {
                data: ['风速', '气压'],
                textStyle: { color: textColor, fontSize: 11 },
                top: 25,
            },
            xAxis: {
                type: 'category', data: data.times,
                axisLabel: { color: textColor, fontSize: 11 },
            },
            yAxis: [
                {
                    type: 'value', name: '风速 (kt)',
                    nameTextStyle: { color: '#ff6b6b' },
                    axisLabel: { color: textColor },
                    splitLine: { lineStyle: { color: gridLineColor } },
                },
                {
                    type: 'value', name: '气压 (hPa)',
                    nameTextStyle: { color: '#70a1ff' },
                    axisLabel: { color: textColor },
                    splitLine: { show: false },
                },
            ],
            series: [
                {
                    name: '风速', type: 'line', data: data.winds,
                    yAxisIndex: 0,
                    lineStyle: { color: '#ff6b6b', width: 2 },
                    itemStyle: { color: '#ff6b6b' },
                    symbol: 'circle', symbolSize: 5,
                },
                {
                    name: '气压', type: 'line', data: data.pressures,
                    yAxisIndex: 1,
                    lineStyle: { color: '#70a1ff', width: 2, type: 'dashed' },
                    itemStyle: { color: '#70a1ff' },
                    symbol: 'diamond', symbolSize: 5,
                },
            ],
            grid: { top: 55, right: 65, bottom: 30, left: 55 },
            backgroundColor: 'transparent',
        }, true);
    });
});

// --- Responsive resize ---
window.addEventListener('resize', function() {
    chartSST.resize();
    chartNino.resize();
    chartSOI.resize();
    chartStorm.resize();
});