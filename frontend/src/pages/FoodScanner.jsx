import React, { useState, useRef } from 'react';
import { api } from '../services/api';
import NutritionCards from '../components/NutritionCards';
import HealthReportBadge from '../components/HealthReportBadge';
import DhasaLogo from '../components/DhasaLogo';
import {
  Camera,
  Upload,
  Search,
  CheckCircle2,
  Sparkles,
  AlertTriangle,
  RotateCcw,
  Sliders,
  Plus,
  Trash2,
  Bot,
  Edit3,
} from 'lucide-react';

export default function FoodScanner({ setActiveTab, onSelectRecipe, onAskAssistant }) {
  const [activeMode, setActiveMode] = useState('upload');
  const [imagePreview, setImagePreview] = useState(null);
  const [imageFile, setImageFile] = useState(null);
  const [manualQuery, setManualQuery] = useState('');
  const [customHint, setCustomHint] = useState('');
  const [prepStyle, setPrepStyle] = useState('cooked');
  const [portionMultiplier, setPortionMultiplier] = useState(1.0);
  const [loading, setLoading] = useState(false);
  const [scanResult, setScanResult] = useState(null);
  const [error, setError] = useState(null);

  // Plate correction / multi-food editor
  const [editingPlate, setEditingPlate] = useState(false);
  const [editableItems, setEditableItems] = useState([]);
  const [newPlateFood, setNewPlateFood] = useState('');

  const fileInputRef = useRef(null);
  const videoRef = useRef(null);
  const [cameraActive, setCameraActive] = useState(false);

  const syncEditableItems = (result) => {
    if (result?.recognized_items?.length) {
      setEditableItems(
        result.recognized_items.map((item) => ({
          food_name: item.name,
          portion_multiplier: item.portion_multiplier || 1.0,
        }))
      );
    } else if (result?.identified_food) {
      setEditableItems([{ food_name: result.identified_food, portion_multiplier: 1.0 }]);
    }
  };

  const handleFileChange = (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setImageFile(file);
    const reader = new FileReader();
    reader.onload = () => setImagePreview(reader.result);
    reader.readAsDataURL(file);
    performImageScan(file, customHint, portionMultiplier, 'upload');
  };

  const startCamera = async () => {
    setError(null);
    try {
      setCameraActive(true);
      const stream = await navigator.mediaDevices.getUserMedia({ video: { facingMode: 'environment' } });
      if (videoRef.current) {
        videoRef.current.srcObject = stream;
      }
    } catch {
      setError('Camera access denied or unavailable. You can upload an image from your gallery instead.');
      setCameraActive(false);
    }
  };

  const stopCamera = () => {
    if (videoRef.current?.srcObject) {
      videoRef.current.srcObject.getTracks().forEach((track) => track.stop());
      videoRef.current.srcObject = null;
    }
    setCameraActive(false);
  };

  const capturePhoto = () => {
    if (!videoRef.current) return;
    const canvas = document.createElement('canvas');
    canvas.width = videoRef.current.videoWidth || 640;
    canvas.height = videoRef.current.videoHeight || 480;
    const ctx = canvas.getContext('2d');
    ctx.drawImage(videoRef.current, 0, 0, canvas.width, canvas.height);

    canvas.toBlob(
      (blob) => {
        if (!blob) return;
        const file = new File([blob], 'camera-capture.jpg', { type: 'image/jpeg' });
        setImageFile(file);
        setImagePreview(canvas.toDataURL('image/jpeg'));
        stopCamera();
        performImageScan(file, customHint, portionMultiplier, 'camera');
      },
      'image/jpeg',
      0.9
    );
  };

  const performImageScan = async (file, hint, mult, mode = 'upload') => {
    setLoading(true);
    setError(null);
    setEditingPlate(false);
    try {
      const formData = new FormData();
      formData.append('file', file);
      if (hint && hint.trim()) formData.append('custom_hint', hint.trim());
      formData.append('portion_multiplier', mult || 1.0);
      formData.append('scan_mode', mode);
      formData.append('preparation_style', prepStyle);
      const result = await api.scanImage(formData);
      setScanResult(result);
      syncEditableItems(result);
    } catch (err) {
      setError(err.message || 'Scanning failed. Please verify backend connection.');
    } finally {
      setLoading(false);
    }
  };

  const performTextScan = async (queryText, mult, saveHistory = true, existingScanId = null) => {
    if (!queryText.trim()) return;
    setLoading(true);
    setError(null);
    try {
      const formData = new FormData();
      formData.append('food_name', queryText.trim());
      formData.append('portion_multiplier', mult || 1.0);
      formData.append('preparation_style', prepStyle);
      formData.append('save_to_history', String(saveHistory));
      if (existingScanId) formData.append('scan_id', String(existingScanId));
      const result = await api.scanText(formData);
      setScanResult(result);
      syncEditableItems(result);
    } catch (err) {
      setError(err.message || 'Food lookup failed.');
    } finally {
      setLoading(false);
    }
  };

  const handlePortionChange = async (mult) => {
    setPortionMultiplier(mult);
    if (!scanResult) return;
    const updatedItems = (editableItems.length ? editableItems : [{ food_name: scanResult.identified_food, portion_multiplier: 1.0 }]).map(
      (it) => ({ ...it, portion_multiplier: mult })
    );
    setEditableItems(updatedItems);
    setLoading(true);
    try {
      const updated = await api.confirmPlate({
        scan_id: scanResult.scan_id,
        items: updatedItems,
        scan_mode: 'portion_update',
      });
      setScanResult(updated);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleSavePlateCorrection = async () => {
    const clean = editableItems.filter((i) => i.food_name.trim());
    if (!clean.length) return;
    setLoading(true);
    setError(null);
    try {
      const updated = await api.confirmPlate({
        scan_id: scanResult?.scan_id,
        items: clean,
        scan_mode: 'correction',
      });
      setScanResult(updated);
      syncEditableItems(updated);
      setEditingPlate(false);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleRescan = () => {
    if (imageFile) {
      performImageScan(imageFile, customHint, portionMultiplier, activeMode === 'camera' ? 'camera' : 'upload');
    } else {
      setScanResult(null);
      setImagePreview(null);
      setError(null);
    }
  };

  return (
    <div className="space-y-6 pb-16 max-w-5xl mx-auto">
      {/* Header with Official DHASA AI Logo */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl p-5 shadow-sm">
        <div className="space-y-1">
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-brand-100 dark:bg-brand-950 text-brand-700 dark:text-brand-300 text-xs font-bold border border-brand-200 dark:border-brand-800">
            <Camera className="w-3.5 h-3.5" />
            <span>DHASA AI Food Scanner</span>
          </div>
          <h1 className="text-xl sm:text-2xl font-extrabold text-slate-900 dark:text-white">
            AI Food Scanner &amp; Multi-Food Plate Analyzer
          </h1>
          <p className="text-xs sm:text-sm text-slate-500 max-w-2xl">
            Capture with your camera, upload a gallery image, or enter single/multiple plate items in English, Tamil, or Tanglish.
          </p>
        </div>
        <div className="bg-black p-1.5 rounded-xl border border-slate-800 self-start shrink-0">
          <DhasaLogo className="h-14 w-auto" />
        </div>
      </div>

      {/* Mode Selector */}
      <div className="flex flex-wrap items-center gap-2">
        <button
          onClick={() => {
            setActiveMode('camera');
            startCamera();
          }}
          className={`px-4 py-2 rounded-xl text-xs sm:text-sm font-bold flex items-center gap-2 transition-colors ${
            activeMode === 'camera'
              ? 'bg-brand-500 text-white shadow-sm'
              : 'bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 text-slate-700 dark:text-slate-300'
          }`}
        >
          <Camera className="w-4 h-4" />
          <span>Open Camera</span>
        </button>

        <button
          onClick={() => {
            stopCamera();
            setActiveMode('upload');
            fileInputRef.current?.click();
          }}
          className={`px-4 py-2 rounded-xl text-xs sm:text-sm font-bold flex items-center gap-2 transition-colors ${
            activeMode === 'upload'
              ? 'bg-brand-500 text-white shadow-sm'
              : 'bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 text-slate-700 dark:text-slate-300'
          }`}
        >
          <Upload className="w-4 h-4" />
          <span>Upload from Gallery</span>
        </button>

        <button
          onClick={() => {
            stopCamera();
            setActiveMode('manual');
          }}
          className={`px-4 py-2 rounded-xl text-xs sm:text-sm font-bold flex items-center gap-2 transition-colors ${
            activeMode === 'manual'
              ? 'bg-brand-500 text-white shadow-sm'
              : 'bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 text-slate-700 dark:text-slate-300'
          }`}
        >
          <Search className="w-4 h-4" />
          <span>Type Meal / Multi-Food Plate</span>
        </button>

        <input
          type="file"
          accept="image/*"
          ref={fileInputRef}
          onChange={handleFileChange}
          className="hidden"
        />

        <select
          value={prepStyle}
          onChange={(e) => setPrepStyle(e.target.value)}
          className="px-3 py-2 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 text-xs font-bold capitalize"
          aria-label="Preparation variation"
        >
          <option value="cooked">Preparation: Cooked</option>
          <option value="raw">Preparation: Raw</option>
          <option value="fried">Preparation: Fried</option>
          <option value="processed">Preparation: Processed</option>
          <option value="dry">Preparation: Dry</option>
        </select>
      </div>

      {/* Scanner Input Card */}
      <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl p-5 shadow-sm space-y-4">
        {activeMode === 'camera' && cameraActive && (
          <div className="space-y-3">
            <video
              ref={videoRef}
              autoPlay
              playsInline
              muted
              className="w-full max-h-80 rounded-2xl bg-black object-cover"
            />
            <div className="flex flex-wrap gap-2">
              <button
                onClick={capturePhoto}
                className="px-5 py-2.5 rounded-xl bg-brand-500 hover:bg-brand-600 text-white font-bold text-xs sm:text-sm flex items-center gap-2"
              >
                <Camera className="w-4 h-4" />
                <span>Capture &amp; Analyze</span>
              </button>
              <button
                onClick={stopCamera}
                className="px-4 py-2.5 rounded-xl bg-slate-100 dark:bg-slate-800 text-xs font-bold"
              >
                Cancel Camera
              </button>
            </div>
          </div>
        )}

        {activeMode === 'manual' && (
          <form
            onSubmit={(e) => {
              e.preventDefault();
              setImageFile(null);
              setImagePreview(null);
              performTextScan(manualQuery, portionMultiplier, true);
            }}
            className="space-y-3"
          >
            <label className="text-xs font-bold uppercase tracking-wider text-slate-500">
              Enter Single Food or Comma-Separated Mixed Plate (English / Tamil / Tanglish)
            </label>
            <div className="flex flex-col sm:flex-row gap-2">
              <input
                type="text"
                value={manualQuery}
                onChange={(e) => setManualQuery(e.target.value)}
                placeholder="e.g. Idli, Sambar, Boiled Egg  or  இட்லி  or  Soya Chunks"
                className="flex-1 px-4 py-2.5 rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-sm focus:outline-none focus:ring-2 focus:ring-brand-500"
              />
              <button
                type="submit"
                disabled={loading || !manualQuery.trim()}
                className="px-5 py-2.5 rounded-xl bg-brand-500 hover:bg-brand-600 disabled:opacity-50 text-white font-bold text-xs sm:text-sm"
              >
                Analyze Meal
              </button>
            </div>
          </form>
        )}

        {activeMode !== 'manual' && !cameraActive && (
          <div className="space-y-3">
            <div className="flex flex-col sm:flex-row sm:items-center gap-3">
              <input
                type="text"
                value={customHint}
                onChange={(e) => setCustomHint(e.target.value)}
                placeholder="Optional plate hint (e.g. '2 Idli, Sambar' if photo has mixed items)"
                className="flex-1 px-4 py-2 rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-xs"
              />
              <button
                onClick={() => fileInputRef.current?.click()}
                className="px-4 py-2 rounded-xl bg-slate-100 dark:bg-slate-800 hover:bg-slate-200 dark:hover:bg-slate-700 text-xs font-bold flex items-center gap-2 shrink-0"
              >
                <Upload className="w-4 h-4" />
                <span>Choose Image</span>
              </button>
            </div>

            {imagePreview && (
              <div className="flex flex-col sm:flex-row items-start sm:items-center gap-4 pt-2">
                <img
                  src={imagePreview}
                  alt="Captured meal preview"
                  className="w-36 h-28 object-cover rounded-xl border border-slate-200 dark:border-slate-700"
                />
                <div className="flex flex-wrap gap-2">
                  <button
                    onClick={handleRescan}
                    disabled={loading}
                    className="px-4 py-2 rounded-xl bg-brand-500 hover:bg-brand-600 text-white text-xs font-bold inline-flex items-center gap-1.5"
                  >
                    <RotateCcw className="w-3.5 h-3.5" />
                    <span>Rescan Photo</span>
                  </button>
                </div>
              </div>
            )}
          </div>
        )}

        {loading && (
          <div className="py-4 flex items-center gap-2.5 text-xs font-bold text-brand-600 dark:text-brand-400">
            <div className="w-4 h-4 border-2 border-brand-500 border-t-transparent rounded-full animate-spin" />
            <span>Analyzing food image and matching verified nutrition database...</span>
          </div>
        )}

        {error && (
          <div className="p-3.5 rounded-xl bg-red-50 dark:bg-red-950/50 border border-red-200 dark:border-red-800 text-red-700 dark:text-red-300 text-xs font-semibold flex items-center gap-2">
            <AlertTriangle className="w-4 h-4 shrink-0" />
            <span>{error}</span>
          </div>
        )}
      </div>

      {/* Scan Result Display */}
      {scanResult && (
        <div className="space-y-6">
          {/* Confidence / Confirmation Alert */}
          {scanResult.needs_confirmation && (
            <div className="p-4 rounded-2xl bg-amber-50 dark:bg-amber-950/50 border border-amber-300 dark:border-amber-800 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
              <div className="flex items-start gap-2.5 text-amber-900 dark:text-amber-200">
                <AlertTriangle className="w-5 h-5 shrink-0 text-amber-500 mt-0.5" />
                <div className="text-xs space-y-0.5">
                  <p className="font-extrabold">Please Confirm or Correct Food Recognition</p>
                  <p>
                    AI confidence is {Math.round(scanResult.confidence * 100)}%. Click &ldquo;Correct Food / Edit Plate&rdquo; if the dish or portion needs adjustment.
                  </p>
                </div>
              </div>
              <button
                onClick={() => setEditingPlate(true)}
                className="px-3.5 py-2 rounded-xl bg-amber-500 hover:bg-amber-600 text-white text-xs font-bold shrink-0"
              >
                Confirm / Correct Food
              </button>
            </div>
          )}

          {/* Identified Food Header Card */}
          <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl p-5 shadow-sm flex flex-col md:flex-row gap-5 items-start md:items-center justify-between">
            <div className="flex items-center gap-4">
              <img
                src={imagePreview || scanResult.food_image_url || '/food-placeholder.svg'}
                onError={(e) => {
                  e.currentTarget.src = '/food-placeholder.svg';
                }}
                alt={scanResult.identified_food}
                className="w-24 h-24 rounded-2xl object-cover border border-slate-200 dark:border-slate-700 shrink-0"
              />
              <div className="space-y-1">
                <div className="flex flex-wrap items-center gap-2">
                  <span className="px-2.5 py-0.5 rounded-full bg-emerald-100 dark:bg-emerald-950 text-emerald-700 dark:text-emerald-300 text-[11px] font-bold">
                    {Math.round(scanResult.confidence * 100)}% Confidence
                  </span>
                  {scanResult.is_multi_food_plate && (
                    <span className="px-2.5 py-0.5 rounded-full bg-sky-100 dark:bg-sky-950 text-sky-700 dark:text-sky-300 text-[11px] font-bold">
                      Multi-Food Plate ({scanResult.recognized_items.length} items)
                    </span>
                  )}
                </div>
                <h2 className="text-lg sm:text-xl font-extrabold text-slate-900 dark:text-white">
                  {scanResult.identified_food}
                </h2>
                {scanResult.tamil_name && (
                  <p className="text-xs font-bold text-brand-600 dark:text-brand-400">{scanResult.tamil_name}</p>
                )}
                <p className="text-xs text-slate-500">
                  Estimated Portion: <span className="font-bold text-slate-700 dark:text-slate-300">{scanResult.serving_size}</span> &bull; Source: {scanResult.data_source}
                </p>
              </div>
            </div>

            <div className="flex flex-wrap gap-2">
              <button
                onClick={() => setEditingPlate((prev) => !prev)}
                className="px-3.5 py-2 rounded-xl bg-slate-100 dark:bg-slate-800 hover:bg-slate-200 dark:hover:bg-slate-700 text-xs font-bold inline-flex items-center gap-1.5"
              >
                <Edit3 className="w-3.5 h-3.5" />
                <span>Correct Food / Edit Plate</span>
              </button>
              <button
                onClick={handleRescan}
                className="px-3.5 py-2 rounded-xl bg-slate-100 dark:bg-slate-800 hover:bg-slate-200 dark:hover:bg-slate-700 text-xs font-bold inline-flex items-center gap-1.5"
              >
                <RotateCcw className="w-3.5 h-3.5" />
                <span>Rescan</span>
              </button>
              {onAskAssistant && (
                <button
                  onClick={() => onAskAssistant(scanResult.scan_id)}
                  className="px-3.5 py-2 rounded-xl bg-brand-500 hover:bg-brand-600 text-white text-xs font-bold inline-flex items-center gap-1.5"
                >
                  <Bot className="w-3.5 h-3.5" />
                  <span>Ask DHASA AI</span>
                </button>
              )}
            </div>
          </div>

          {/* Interactive Plate Correction & Multi-Food Editor */}
          {editingPlate && (
            <div className="bg-slate-50 dark:bg-slate-900 border border-brand-400/50 rounded-2xl p-5 space-y-4">
              <h3 className="font-extrabold text-sm text-slate-900 dark:text-white">
                Correct Recognized Food(s) &amp; Individual Portions
              </h3>
              <div className="space-y-2.5">
                {editableItems.map((item, idx) => (
                  <div key={idx} className="flex flex-col sm:flex-row gap-2 items-stretch sm:items-center">
                    <input
                      type="text"
                      value={item.food_name}
                      onChange={(e) => {
                        const copy = [...editableItems];
                        copy[idx].food_name = e.target.value;
                        setEditableItems(copy);
                      }}
                      placeholder="Food name (English, Tamil, or Tanglish)"
                      className="flex-1 px-3 py-2 rounded-xl bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-xs font-semibold"
                    />
                    <div className="flex items-center gap-2">
                      <label className="text-[11px] font-bold text-slate-500">Servings:</label>
                      <input
                        type="number"
                        step="0.25"
                        min="0.25"
                        max="6"
                        value={item.portion_multiplier}
                        onChange={(e) => {
                          const copy = [...editableItems];
                          copy[idx].portion_multiplier = parseFloat(e.target.value) || 1.0;
                          setEditableItems(copy);
                        }}
                        className="w-20 px-2.5 py-2 rounded-xl bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-xs font-bold"
                      />
                      {editableItems.length > 1 && (
                        <button
                          onClick={() => setEditableItems(editableItems.filter((_, i) => i !== idx))}
                          className="p-2 rounded-lg text-red-500 hover:bg-red-50 dark:hover:bg-red-950/40"
                        >
                          <Trash2 className="w-4 h-4" />
                        </button>
                      )}
                    </div>
                  </div>
                ))}
              </div>

              {/* Add another item to plate */}
              <div className="flex flex-col sm:flex-row gap-2 pt-2 border-t border-slate-200 dark:border-slate-800">
                <input
                  type="text"
                  value={newPlateFood}
                  onChange={(e) => setNewPlateFood(e.target.value)}
                  placeholder="Add another item on plate (e.g. Sambar, Boiled Egg, Curd)"
                  className="flex-1 px-3 py-2 rounded-xl bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-xs"
                />
                <button
                  type="button"
                  onClick={() => {
                    if (!newPlateFood.trim()) return;
                    setEditableItems([...editableItems, { food_name: newPlateFood.trim(), portion_multiplier: 1.0 }]);
                    setNewPlateFood('');
                  }}
                  className="px-3.5 py-2 rounded-xl bg-slate-200 dark:bg-slate-800 text-xs font-bold inline-flex items-center gap-1"
                >
                  <Plus className="w-3.5 h-3.5" />
                  <span>Add Item to Plate</span>
                </button>
              </div>

              <div className="flex justify-end gap-2">
                <button
                  onClick={() => setEditingPlate(false)}
                  className="px-4 py-2 rounded-xl text-xs font-bold text-slate-600 dark:text-slate-400"
                >
                  Cancel
                </button>
                <button
                  onClick={handleSavePlateCorrection}
                  className="px-4 py-2 rounded-xl bg-brand-500 hover:bg-brand-600 text-white text-xs font-bold inline-flex items-center gap-1.5"
                >
                  <CheckCircle2 className="w-4 h-4" />
                  <span>Save &amp; Recalculate</span>
                </button>
              </div>
            </div>
          )}

          {/* Portion Multiplier Controls */}
          <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl p-4 shadow-sm flex flex-wrap items-center justify-between gap-3">
            <div className="flex items-center gap-2 text-xs font-bold text-slate-600 dark:text-slate-300">
              <Sliders className="w-4 h-4 text-brand-500" />
              <span>Adjust Serving Size:</span>
            </div>
            <div className="flex flex-wrap gap-2">
              {scanResult.portion_options.map((opt) => (
                <button
                  key={opt.label}
                  onClick={() => handlePortionChange(opt.multiplier)}
                  className={`px-3 py-1.5 rounded-xl text-xs font-bold border transition-colors ${
                    Math.abs(portionMultiplier - opt.multiplier) < 0.05
                      ? 'bg-brand-500 text-white border-brand-500'
                      : 'bg-slate-50 dark:bg-slate-800 border-slate-200 dark:border-slate-700 text-slate-700 dark:text-slate-300'
                  }`}
                >
                  {opt.label}
                </button>
              ))}
            </div>
          </div>

          {/* Multi-Food Plate Breakdown */}
          {scanResult.recognized_items?.length > 1 && (
            <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl p-5 shadow-sm space-y-3">
              <h3 className="font-extrabold text-sm text-slate-900 dark:text-white">
                Plate Breakdown ({scanResult.recognized_items.length} Foods Detected)
              </h3>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                {scanResult.recognized_items.map((item, idx) => (
                  <div
                    key={idx}
                    className="p-3 rounded-xl bg-slate-50 dark:bg-slate-800/60 border border-slate-200 dark:border-slate-700 flex items-center gap-3"
                  >
                    <img
                      src={item.image_url || '/food-placeholder.svg'}
                      onError={(e) => {
                        e.currentTarget.src = '/food-placeholder.svg';
                      }}
                      alt={item.name}
                      className="w-12 h-12 rounded-lg object-cover shrink-0"
                    />
                    <div className="min-w-0 flex-1">
                      <p className="text-xs font-bold text-slate-900 dark:text-white truncate">{item.name}</p>
                      <p className="text-[11px] text-slate-500">
                        {item.serving_label} &bull; {item.calories} kcal &bull; {item.protein}g P / {item.carbs}g C / {item.fats}g F
                      </p>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Uncertainty Note */}
          <div className="p-3.5 rounded-xl bg-slate-100 dark:bg-slate-900 border border-slate-200 dark:border-slate-800 text-xs text-slate-600 dark:text-slate-400">
            <strong>Measurement Transparency:</strong> {scanResult.uncertainty_note}{' '}
            {scanResult.missing_nutrients_note && <span>({scanResult.missing_nutrients_note})</span>}
          </div>

          {/* Full Macro, Fat & Micronutrient Cards */}
          <NutritionCards data={scanResult} />

          {/* Health Report Badge */}
          <HealthReportBadge report={scanResult.health_assessment} />

          {/* High-Protein Alternatives & Recipes */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
            <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl p-5 space-y-3">
              <div className="flex items-center gap-2 text-sm font-extrabold text-slate-900 dark:text-white">
                <Sparkles className="w-4 h-4 text-emerald-500" />
                <span>Affordable High-Protein Alternatives</span>
              </div>
              <div className="space-y-2.5">
                {scanResult.high_protein_alternatives.map((alt, i) => (
                  <div key={i} className="p-3 rounded-xl bg-slate-50 dark:bg-slate-800/60 border border-slate-200/70 dark:border-slate-700/60">
                    <div className="flex justify-between text-xs font-bold">
                      <span>{alt.name}</span>
                      <span className="text-emerald-600 dark:text-emerald-400">{alt.protein}g protein</span>
                    </div>
                    <p className="text-[11px] text-slate-500 mt-1">{alt.saving_tip}</p>
                  </div>
                ))}
              </div>
            </div>

            <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl p-5 space-y-3">
              <h3 className="text-sm font-extrabold text-slate-900 dark:text-white">
                Related Healthy Recipes
              </h3>
              <div className="space-y-2.5">
                {scanResult.recommended_recipes.map((rec) => (
                  <button
                    key={rec.id}
                    onClick={() => onSelectRecipe && onSelectRecipe(rec.id)}
                    className="w-full text-left p-3 rounded-xl bg-slate-50 dark:bg-slate-800/60 hover:border-brand-500 border border-slate-200/70 dark:border-slate-700/60 flex justify-between items-center transition-colors"
                  >
                    <div>
                      <p className="text-xs font-bold text-slate-900 dark:text-white">{rec.name}</p>
                      <p className="text-[11px] text-slate-500">{rec.cuisine} &bull; {rec.prep_time} mins</p>
                    </div>
                    <span className="text-xs font-extrabold text-brand-600 dark:text-brand-400">
                      {rec.protein}g P
                    </span>
                  </button>
                ))}
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
