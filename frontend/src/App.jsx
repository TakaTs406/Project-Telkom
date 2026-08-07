import { useState } from 'react';

function App() {
  const [file, setFile] = useState(null);
  const [preview, setPreview] = useState(null);
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [selectedModel, setSelectedModel] = useState("yolov8n");
  const [isDragOver, setIsDragOver] = useState(false);

  const handlePrint = () => {
    window.print();
  };

  const processFile = (selectedFile) => {
    if (selectedFile) {
      setFile(selectedFile);
      setPreview(URL.createObjectURL(selectedFile));
      setResult(null);
      setError(null);
    }
  };

  const handleFileChange = (e) => {
    if (e.target.files && e.target.files[0]) {
      processFile(e.target.files[0]);
    }
  };

  const handleDrop = (e) => {
    e.preventDefault();
    setIsDragOver(false);
    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      processFile(e.dataTransfer.files[0]);
    }
  };

  const handleDragOver = (e) => {
    e.preventDefault();
    setIsDragOver(true);
  };

  const handleDragLeave = () => {
    setIsDragOver(false);
  };

  const handleAnalyze = async () => {
    if (!file) {
      setError('Silakan pilih atau tarik foto bukti terlebih dahulu.');
      return;
    }

    setLoading(true);
    setError(null);

    const formData = new FormData();
    formData.append('file', file);
    formData.append('model', selectedModel);

    try {
      const baseUrl = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000';
      const response = await fetch(`${baseUrl}/api/analyze-evidence`, {
        method: 'POST',
        body: formData,
      });

      if (!response.ok) {
        throw new Error('Gagal menghubungi server analisis forensik.');
      }

      const data = await response.json();
      setResult(data);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div style={{ fontFamily: 'Inter, system-ui, sans-serif', backgroundColor: '#0f172a', color: '#f8fafc', minHeight: '100vh', padding: '20px' }}>
      
      {/* Gaya CSS Khusus Cetak / PDF */}
      <style>
        {`
          @media print {
            body {
              background-color: white !important;
              color: black !important;
            }
            body * {
              visibility: hidden;
            }
            #print-area, #print-area * {
              visibility: visible;
            }
            #print-area {
              position: absolute;
              left: 0;
              top: 0;
              width: 100%;
              color: black !important;
            }
            .no-print {
              display: none !important;
            }
            .card-print {
              background: white !important;
              color: black !important;
              border: 1px solid #ccc !important;
              box-shadow: none !important;
            }
          }
        `}
      </style>

      {/* Header Utama Dasbor */}
      <header className="no-print" style={{ borderBottom: '1px solid #1e293b', paddingBottom: '15px', marginBottom: '25px', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <div>
          <h1 style={{ margin: 0, fontSize: '24px', fontWeight: '800', color: '#38bdf8', letterSpacing: '-0.5px' }}>
            🛡️ Dasbor Forensik Bukti Proyek
          </h1>
          <p style={{ margin: '5px 0 0', color: '#94a3b8', fontSize: '14px' }}>
            4-Variable Forensic Engine: EXIF Matcher, Gemini AI Detector, SN OCR & Edge-Normalized ELA Heatmap
          </p>
        </div>
        <div style={{ background: '#1e293b', padding: '6px 12px', borderRadius: '20px', fontSize: '12px', color: '#38bdf8', border: '1px solid #334155' }}>
          ● Engine Active v4.0 (ELA Calibrated)
        </div>
      </header>

      <main style={{ display: 'flex', gap: '25px', flexWrap: 'wrap' }}>
        
        {/* Kolom Kiri: Form Upload */}
        <div className="no-print" style={{ flex: '1', minWidth: '320px', background: '#1e293b', padding: '20px', borderRadius: '12px', border: '1px solid #334155', height: 'fit-content' }}>
          <h3 style={{ marginTop: 0, fontSize: '16px', color: '#f8fafc' }}>1. Unggah Foto Bukti Proyek</h3>
          
          <div style={{ marginBottom: '15px' }}>
            <label style={{ display: 'block', marginBottom: '6px', fontSize: '13px', fontWeight: '600', color: '#cbd5e1' }}>Pilih Model AI Objek:</label>
            <select 
              value={selectedModel} 
              onChange={(e) => setSelectedModel(e.target.value)} 
              style={{ width: '100%', padding: '10px', borderRadius: '6px', background: '#0f172a', border: '1px solid #334155', color: '#f8fafc', fontSize: '14px' }}
            >
              <option value="yolov8n">Model Standar AI (Bawaan)</option>
              <option value="custom_inventaris">Model Custom Inventaris Proyek (Server/Laptop/Tumbler)</option>
            </select>
          </div>

          <div 
            onDrop={handleDrop}
            onDragOver={handleDragOver}
            onDragLeave={handleDragLeave}
            style={{
              border: `2px dashed ${isDragOver ? '#38bdf8' : '#475569'}`,
              borderRadius: '8px',
              padding: '20px',
              textAlign: 'center',
              background: isDragOver ? '#0f172a' : 'transparent',
              marginBottom: '15px',
              cursor: 'pointer',
              transition: 'all 0.2s ease'
            }}
            onClick={() => document.getElementById('fileInput').click()}
          >
            <input 
              id="fileInput" 
              type="file" 
              accept="image/*" 
              onChange={handleFileChange} 
              style={{ display: 'none' }} 
            />
            <p style={{ margin: 0, color: '#94a3b8', fontSize: '14px' }}>
              📁 Drag & Drop foto di sini, atau <span style={{ color: '#38bdf8', fontWeight: 'bold' }}>Klik untuk Pilih</span>
            </p>
          </div>

          {preview && (
            <div style={{ marginBottom: '15px', position: 'relative' }}>
              <img src={preview} alt="Pratinjau Foto" style={{ width: '100%', maxHeight: '220px', objectFit: 'contain', borderRadius: '6px', border: '1px solid #334155', background: '#000' }} />
            </div>
          )}

          <button 
            onClick={handleAnalyze} 
            disabled={!file || loading}
            style={{
              background: loading ? '#64748b' : 'linear-gradient(135deg, #0284c7 0%, #0369a1 100%)',
              color: 'white',
              border: 'none',
              padding: '12px 20px',
              borderRadius: '6px',
              cursor: loading || !file ? 'not-allowed' : 'pointer',
              width: '100%',
              fontSize: '15px',
              fontWeight: '700',
              boxShadow: loading ? 'none' : '0 4px 12px rgba(2, 132, 199, 0.3)'
            }}
          >
            {loading ? '🔍 Menganalisis Bukti...' : '⚡ Jalankan Analisis Forensik'}
          </button>

          {error && <p style={{ color: '#f87171', marginTop: '12px', fontSize: '13px' }}>⚠️ {error}</p>}
        </div>

        {/* Kolom Kanan: Laporan Analisis */}
        <div style={{ flex: '2', minWidth: '400px' }}>
          <div className="no-print" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '15px' }}>
            <h3 style={{ margin: 0, fontSize: '18px' }}>2. Laporan Analisis Forensik</h3>
            
            {result && (
              <button 
                onClick={handlePrint}
                style={{
                  background: '#10b981',
                  color: 'white',
                  border: 'none',
                  padding: '8px 16px',
                  borderRadius: '6px',
                  cursor: 'pointer',
                  fontWeight: 'bold',
                  fontSize: '13px'
                }}
              >
                🖨️ Unduh Laporan Audit PDF
              </button>
            )}
          </div>
          
          {!result && !loading && (
            <div className="no-print" style={{ background: '#1e293b', padding: '40px 20px', borderRadius: '12px', border: '1px dashed #334155', textAlign: 'center', color: '#64748b' }}>
              Silakan unggah foto bukti proyek untuk memulai analisis (EXIF vs Geotag, Gemini AI Detector, SN OCR, & ELA Heatmap).
            </div>
          )}

          {result && (
            <div id="print-area" style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
              
              {/* Overall Authenticity Risk Score Card */}
              <div className="card-print" style={{ 
                padding: '20px', borderRadius: '12px', border: `2px solid ${result.status_color}`,
                background: 'linear-gradient(135deg, #1e293b 0%, #0f172a 100%)', display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '15px'
              }}>
                <div>
                  <span style={{ fontSize: '12px', textTransform: 'uppercase', letterSpacing: '1px', color: '#94a3b8' }}>Kesimpulan Keaslian Foto</span>
                  <h2 style={{ margin: '5px 0 0', color: result.status_color, fontSize: '20px' }}>{result.overall_status}</h2>
                  {result.risk_factors.length > 0 && (
                    <ul style={{ margin: '8px 0 0', paddingLeft: '18px', fontSize: '13px', color: '#f87171' }}>
                      {result.risk_factors.map((factor, idx) => (
                        <li key={idx}>{factor}</li>
                      ))}
                    </ul>
                  )}
                </div>

                <div style={{ textAlign: 'center', background: '#0f172a', padding: '15px 25px', borderRadius: '10px', border: '1px solid #334155' }}>
                  <div style={{ fontSize: '32px', fontWeight: '900', color: result.status_color }}>{result.authenticity_score}%</div>
                  <div style={{ fontSize: '11px', color: '#94a3b8' }}>Skor Keaslian</div>
                </div>
              </div>

              {/* BANNER DETEKSI INDIKASI APLIKASI EDIT */}
              <div className="card-print" style={{ 
                padding: '16px 20px', 
                borderRadius: '12px', 
                background: result.var1_geotagging.metadata.is_manipulated_software ? '#450a0a' : '#064e3b',
                border: `1px solid ${result.var1_geotagging.metadata.is_manipulated_software ? '#991b1b' : '#047857'}`,
                display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '10px'
              }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
                  <span style={{ fontSize: '24px' }}>
                    {result.var1_geotagging.metadata.is_manipulated_software ? '⚠️' : '✅'}
                  </span>
                  <div>
                    <h4 style={{ margin: 0, fontSize: '15px', color: result.var1_geotagging.metadata.is_manipulated_software ? '#fca5a5' : '#6ee7b7' }}>
                      {result.var1_geotagging.metadata.is_manipulated_software 
                        ? 'Terindikasi Software Editing Terdeteksi' 
                        : 'Aman: Tidak Ada Indikasi Software Editing'}
                    </h4>
                    <p style={{ margin: '3px 0 0', fontSize: '12px', color: '#cbd5e1' }}>
                      {result.var1_geotagging.metadata.is_manipulated_software
                        ? `Foto ini terdeteksi diproses atau diedit menggunakan software: "${result.var1_geotagging.metadata.software}".`
                        : `Metadata merekam firmware asli kamera (${result.var1_geotagging.metadata.software || 'Camera Original Firmware'}) tanpa jejak aplikasi pengedit gambar.`}
                    </p>
                  </div>
                </div>

                <span style={{
                  padding: '6px 12px',
                  borderRadius: '20px',
                  fontSize: '12px',
                  fontWeight: 'bold',
                  background: result.var1_geotagging.metadata.is_manipulated_software ? '#ef4444' : '#10b981',
                  color: 'white'
                }}>
                  {result.var1_geotagging.metadata.is_manipulated_software ? 'REKAYASA SOFTWARE' : 'FIRMWARE ASLI'}
                </span>
              </div>

              {/* VARIABEL 1: PERBANDINGAN KOMPARATIF EXIF METADATA VS GEOTAG OCR */}
              <div className="card-print" style={{ background: '#1e293b', padding: '20px', borderRadius: '12px', border: '1px solid #334155' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '12px' }}>
                  <h4 style={{ margin: 0, color: '#38bdf8', fontSize: '16px' }}>1. Analisis Perbandingan Komparatif (EXIF vs Geotag Visual)</h4>
                  {result.var1_geotagging.comparison.comparison_status_badge && (
                    <span style={{ 
                      background: '#065f46', 
                      color: '#34d399', 
                      padding: '4px 10px', borderRadius: '12px', fontSize: '12px', fontWeight: 'bold' 
                    }}>
                      {result.var1_geotagging.comparison.comparison_status_badge}
                    </span>
                  )}
                </div>

                <div style={{ padding: '10px 14px', background: '#0f172a', borderRadius: '6px', borderLeft: '4px solid #38bdf8', marginBottom: '15px', fontSize: '13px', color: '#cbd5e1' }}>
                  {result.var1_geotagging.comparison.comparison_summary}
                </div>

                <table style={{ width: '100%', textAlign: 'left', fontSize: '13px', borderCollapse: 'collapse', marginBottom: '15px' }}>
                  <thead>
                    <tr style={{ borderBottom: '2px solid #334155', color: '#94a3b8' }}>
                      <th style={{ padding: '8px 0', width: '25%' }}>Parameter</th>
                      <th style={{ padding: '8px 10px', width: '35%' }}>Data EXIF Tersembunyi (Hardware)</th>
                      <th style={{ padding: '8px 10px', width: '40%' }}>Stempel Geotag Visual (OCR Foto)</th>
                    </tr>
                  </thead>
                  <tbody>
                    <tr style={{ borderBottom: '1px solid #334155' }}>
                      <th style={{ padding: '10px 0', color: '#cbd5e1' }}>Koordinat GPS:</th>
                      <td style={{ padding: '10px' }}>{result.var1_geotagging.comparison.exif_gps}</td>
                      <td style={{ padding: '10px' }}>{result.var1_geotagging.comparison.geotag_gps}</td>
                    </tr>
                    <tr style={{ borderBottom: '1px solid #334155' }}>
                      <th style={{ padding: '10px 0', color: '#cbd5e1' }}>Tanggal & Waktu:</th>
                      <td style={{ padding: '10px' }}>{result.var1_geotagging.comparison.exif_datetime}</td>
                      <td style={{ padding: '10px' }}>{result.var1_geotagging.comparison.geotag_datetime}</td>
                    </tr>
                    <tr style={{ borderBottom: '1px solid #334155' }}>
                      <th style={{ padding: '10px 0', color: '#cbd5e1' }}>Perangkat / Kamera:</th>
                      <td style={{ padding: '10px' }}>{result.var1_geotagging.comparison.device_info}</td>
                      <td style={{ padding: '10px', color: '#94a3b8', fontStyle: 'italic' }}>Terekam di EXIF Hardware</td>
                    </tr>
                    <tr>
                      <th style={{ padding: '10px 0', color: '#cbd5e1' }}>Software / Editor:</th>
                      <td style={{ padding: '10px', color: result.var1_geotagging.comparison.is_software_suspect ? '#f87171' : '#34d399', fontWeight: 'bold' }}>
                        {result.var1_geotagging.comparison.software_info}
                      </td>
                      <td style={{ padding: '10px', color: '#94a3b8', fontStyle: 'italic' }}>
                        {result.var1_geotagging.comparison.is_software_suspect ? '⚠️ Re-saved / Edited by Software' : '✅ Hardware Original'}
                      </td>
                    </tr>
                  </tbody>
                </table>

                {result.var1_geotagging.metadata.gps_latitude && result.var1_geotagging.metadata.gps_longitude && (
                  <div className="no-print">
                    <iframe
                      title="Peta Lokasi"
                      width="100%"
                      height="200"
                      frameBorder="0"
                      src={`https://www.openstreetmap.org/export/embed.html?bbox=${result.var1_geotagging.metadata.gps_longitude - 0.005},${result.var1_geotagging.metadata.gps_latitude - 0.005},${result.var1_geotagging.metadata.gps_longitude + 0.005},${result.var1_geotagging.metadata.gps_latitude + 0.005}&layer=mapnik&marker=${result.var1_geotagging.metadata.gps_latitude},${result.var1_geotagging.metadata.gps_longitude}`}
                      style={{ border: '1px solid #334155', borderRadius: '6px' }}
                    ></iframe>
                  </div>
                )}
              </div>

              {/* VARIABEL 2: Deteksi Logo & Watermark AI */}
              <div className="card-print" style={{ background: '#1e293b', padding: '20px', borderRadius: '12px', border: '1px solid #334155' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '12px' }}>
                  <h4 style={{ margin: 0, color: '#38bdf8', fontSize: '16px' }}>2. Deteksi Logo & Watermark Generative AI</h4>
                  <span style={{ background: result.var2_ai_logo_detection.is_ai_generated ? '#991b1b' : '#065f46', color: result.var2_ai_logo_detection.is_ai_generated ? '#f87171' : '#34d399', padding: '4px 10px', borderRadius: '12px', fontSize: '12px', fontWeight: 'bold' }}>
                    {result.var2_ai_logo_detection.brand}
                  </span>
                </div>
                <p style={{ fontSize: '13px', color: '#cbd5e1', margin: '0 0 10px' }}>{result.var2_ai_logo_detection.details}</p>
                {result.var2_ai_logo_detection.methods.length > 0 && (
                  <div style={{ display: 'flex', gap: '8px', flexWrap: 'wrap' }}>
                    {result.var2_ai_logo_detection.methods.map((method, idx) => (
                      <span key={idx} style={{ background: '#0f172a', color: '#38bdf8', padding: '4px 8px', borderRadius: '4px', fontSize: '11px', border: '1px solid #334155' }}>
                        Metode: {method}
                      </span>
                    ))}
                  </div>
                )}
              </div>

              {/* VARIABEL 3: Ekstraksi Nomor Seri (Serial Number / SN) */}
              <div className="card-print" style={{ background: '#1e293b', padding: '20px', borderRadius: '12px', border: '1px solid #334155' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '12px' }}>
                  <h4 style={{ margin: 0, color: '#38bdf8', fontSize: '16px' }}>3. Deteksi Nomor Seri Inventaris (SN & Model MT)</h4>
                  <span style={{ background: result.var3_serial_number.has_serial_number ? '#065f46' : '#334155', color: result.var3_serial_number.has_serial_number ? '#34d399' : '#94a3b8', padding: '4px 10px', borderRadius: '12px', fontSize: '12px', fontWeight: 'bold' }}>
                    {result.var3_serial_number.has_serial_number ? 'Terdeteksi Stiker SN' : 'Tidak Ditemukan SN'}
                  </span>
                </div>

                {result.var3_serial_number.detected_serials.length > 0 ? (
                  <div style={{ display: 'flex', gap: '10px', flexWrap: 'wrap', marginBottom: '10px' }}>
                    {result.var3_serial_number.detected_serials.map((sn_item, idx) => (
                      <div key={idx} style={{ background: '#0f172a', border: '1px solid #0284c7', padding: '8px 14px', borderRadius: '6px' }}>
                        <span style={{ fontSize: '11px', color: '#94a3b8', display: 'block' }}>{sn_item.type}</span>
                        <strong style={{ fontSize: '15px', color: '#38bdf8' }}>{sn_item.value}</strong>
                      </div>
                    ))}
                  </div>
                ) : (
                  <p style={{ fontSize: '13px', color: '#94a3b8', fontStyle: 'italic', margin: 0 }}>Tidak terdeteksi nomor seri fisik dari stiker pada foto ini.</p>
                )}
              </div>

              {/* VARIABEL 4: Analisis Integritas Piksel & ELA (Error Level Analysis) */}
              {result.var4_ela_analysis && (
                <div className="card-print" style={{ background: '#1e293b', padding: '20px', borderRadius: '12px', border: '1px solid #334155' }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '12px' }}>
                    <h4 style={{ margin: 0, color: '#38bdf8', fontSize: '16px' }}>4. Analisis Integritas Piksel & ELA (Error Level Analysis)</h4>
                    <span style={{ 
                      background: result.var4_ela_analysis.is_manipulated ? '#991b1b' : '#065f46', 
                      color: result.var4_ela_analysis.is_manipulated ? '#f87171' : '#34d399', 
                      padding: '4px 10px', borderRadius: '12px', fontSize: '12px', fontWeight: 'bold' 
                    }}>
                      {result.var4_ela_analysis.is_manipulated ? 'Terindikasi Editan Manual (Copy-Paste)' : 'Integritas Piksel Valid'}
                    </span>
                  </div>

                  <div style={{ padding: '10px 14px', background: '#0f172a', borderRadius: '6px', borderLeft: `4px solid ${result.var4_ela_analysis.is_manipulated ? '#f87171' : '#38bdf8'}`, marginBottom: '15px', fontSize: '13px', color: '#cbd5e1' }}>
                    {result.var4_ela_analysis.summary}
                  </div>

                  {result.var4_ela_analysis.heatmap_b64 && (
                    <div>
                      <span style={{ fontSize: '12px', color: '#94a3b8', display: 'block', marginBottom: '8px' }}>
                        📸 Peta Warna Panas ELA (Heatmap Blend & Bounding Box Anomali):
                      </span>
                      <img 
                        src={result.var4_ela_analysis.heatmap_b64} 
                        alt="Peta Warna ELA Heatmap" 
                        style={{ width: '100%', maxHeight: '350px', objectFit: 'contain', borderRadius: '6px', border: '1px solid #334155', background: '#000' }} 
                      />
                    </div>
                  )}
                </div>
              )}

            </div>
          )}
        </div>
      </main>
    </div>
  );
}

export default App;