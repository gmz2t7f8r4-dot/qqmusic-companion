function run(input, records) {
    var DEBUG = false;

    function mmss(v) {
        v = Math.max(0, Math.round(Number(v) || 0));
        var m = Math.floor(v / 60), r = v % 60;
        return m + ':' + (r < 10 ? '0' + r : String(r));
    }

    var data;
    try {
        data = records.request('now-playing', { method: 'GET', path: '/hook/now-playing' });
    } catch (e) {
        if (DEBUG) return { materials: [{ sourceId: 'now-playing-debug', title: '听歌hook', text: '请求出错：' + e }] };
        return { materials: [] };
    }

    if (DEBUG && (!data || typeof data !== 'object')) {
        return { materials: [{ sourceId: 'now-playing-debug', title: '听歌hook', text: '返回不是对象：' + String(data).slice(0, 200) }] };
    }
    if (!data || data.ok === false) return { materials: [] };
    if (data.stale_reason) return { materials: [] };
    if (!(data.collector || {}).online) return { materials: [] };
    if (data.playback !== 'playing') return { materials: [] };

    var t = data.track || {};
    var line = '【正在听】' + (t.title || '未知') + ' · ' + (t.artist || '未知');
    line += '｜放到 ' + mmss(data.position_seconds);
    if (data.duration_seconds) {
        line += ' / 全长 ' + mmss(data.duration_seconds);
    } else {
        line += '（这首时长查不到，进度是估的）';
    }
    if (t.album && t.album !== t.title) line += '｜专辑 ' + t.album;

    return { materials: [{ sourceId: 'now-playing', title: '听歌状态', text: line }] };
}
