/**
 * GestureController - 手势识别控制器
 *
 * 使用 MediaPipe Hands (通过 CDN 加载) 实现手势识别控制。
 * 完全在浏览器端运行，不需要后端支持。
 *
 * 手势映射:
 * - 👊 握拳 = 前进 (fist)
 * - ✋ 张开手掌 = 停止/后退 (open)
 * - 👈 手掌左倾 = 左转 (tilt_left)
 * - 👉 手掌右倾 = 右转 (tilt_right)
 * - ✌️ 剪刀手 = 使用道具1 (peace)
 * - 🤟 三指 = 使用道具2 (three)
 * - 👍 点赞 = 加速 (thumbs_up)
 *
 * 用法:
 *   const gc = new GestureController({
 *     videoElement: document.getElementById('gestureVideo'),
 *     onGesture: (gesture) => console.log('手势:', gesture),
 *     holdThreshold: 0.3,
 *   });
 *   gc.start();
 *   // ...
 *   gc.stop();
 */

class GestureController {
  /**
   * @param {Object} options
   * @param {HTMLVideoElement} options.videoElement - 视频元素
   * @param {function(string): void} options.onGesture - 手势识别回调
   * @param {function(Object): void} [options.onResults] - 原始识别结果回调
   * @param {number} [options.holdThreshold=0.3] - 手势保持阈值(秒)
   * @param {number} [options.maxNumHands=1] - 最大检测手数
   * @param {number} [options.minDetectionConfidence=0.6] - 检测置信度阈值
   * @param {string} [options.cdnBase='https://cdn.jsdelivr.net/npm/@mediapipe/hands'] - MediaPipe CDN 地址
   */
  constructor(options = {}) {
    this.videoElement = options.videoElement;
    this.onGesture = options.onGesture || (() => {});
    this.onResults = options.onResults || null;
    this.holdThreshold = options.holdThreshold || 0.3;
    this.maxNumHands = options.maxNumHands || 1;
    this.minDetectionConfidence = options.minDetectionConfidence || 0.6;
    this.cdnBase = options.cdnBase || 'https://cdn.jsdelivr.net/npm/@mediapipe/hands';

    this._hands = null;
    this._camera = null;
    this._stream = null;
    this._running = false;
    this._lastGesture = '';
    this._gestureHoldTime = 0;
    this._currentGesture = 'none';
    this._scriptsLoaded = false;
  }

  /**
   * 当前识别到的手势
   * @type {string}
   */
  get currentGesture() {
    return this._currentGesture;
  }

  /**
   * 是否正在运行
   * @type {boolean}
   */
  get isRunning() {
    return this._running;
  }

  /**
   * 加载 MediaPipe Hands 脚本
   * @returns {Promise<void>}
   */
  async loadScripts() {
    if (this._scriptsLoaded) return;
    if (window.Hands && window.Camera) {
      this._scriptsLoaded = true;
      return;
    }

    const loadScript = (src) => new Promise((resolve, reject) => {
      // 检查是否已加载
      if (document.querySelector(`script[src="${src}"]`)) {
        resolve();
        return;
      }
      const script = document.createElement('script');
      script.src = src;
      script.onload = resolve;
      script.onerror = reject;
      document.head.appendChild(script);
    });

    try {
      await loadScript(`${this.cdnBase}/hands.js`);
      await loadScript('https://cdn.jsdelivr.net/npm/@mediapipe/camera_utils/camera_utils.js');
      this._scriptsLoaded = true;
    } catch (err) {
      throw new Error('Failed to load MediaPipe Hands: ' + err.message);
    }
  }

  /**
   * 启动手势识别
   * @returns {Promise<void>}
   */
  async start() {
    if (this._running) return;

    if (!this.videoElement) {
      throw new Error('No video element provided');
    }

    // 加载脚本
    try {
      await this.loadScripts();
    } catch (err) {
      throw new Error('Failed to load gesture recognition model: ' + err.message);
    }

    // 请求摄像头权限
    try {
      this._stream = await navigator.mediaDevices.getUserMedia({
        video: { width: 320, height: 240, facingMode: 'user' },
        audio: false,
      });
      this.videoElement.srcObject = this._stream;
    } catch (err) {
      throw new Error('Cannot access camera: ' + err.message);
    }

    // 初始化 Hands
    this._hands = new Hands({
      locateFile: (file) => `${this.cdnBase}/${file}`,
    });
    this._hands.setOptions({
      maxNumHands: this.maxNumHands,
      modelComplexity: 0,
      minDetectionConfidence: this.minDetectionConfidence,
      minTrackingConfidence: 0.5,
    });
    this._hands.onResults((results) => this._handleResults(results));

    // 启动摄像头工具
    this._camera = new Camera(this.videoElement, {
      onFrame: async () => {
        if (this._hands && this._running) {
          await this._hands.send({ image: this.videoElement });
        }
      },
      width: 320,
      height: 240,
    });
    this._camera.start();
    this._running = true;
  }

  /**
   * 停止手势识别
   */
  stop() {
    this._running = false;
    this._currentGesture = 'none';

    if (this._camera) {
      try { this._camera.stop(); } catch (e) {}
      this._camera = null;
    }
    if (this._hands) {
      try { this._hands.close(); } catch (e) {}
      this._hands = null;
    }
    if (this._stream) {
      this._stream.getTracks().forEach(t => t.stop());
      this._stream = null;
    }
    if (this.videoElement) {
      this.videoElement.srcObject = null;
    }
    this._lastGesture = '';
    this._gestureHoldTime = 0;
  }

  /**
   * 处理识别结果
   * @private
   */
  _handleResults(results) {
    if (this.onResults) {
      this.onResults(results);
    }

    if (!results.multiHandLandmarks || results.multiHandLandmarks.length === 0) {
      this._currentGesture = 'none';
      this._lastGesture = '';
      this._gestureHoldTime = 0;
      return;
    }

    const landmarks = results.multiHandLandmarks[0];
    const gesture = this._detectGesture(landmarks);

    if (gesture !== this._lastGesture) {
      this._lastGesture = gesture;
      this._gestureHoldTime = 0;
    } else {
      this._gestureHoldTime += 1 / 30; // 约 30fps
    }

    // 手势保持超过阈值才触发
    if (this._gestureHoldTime >= this.holdThreshold && gesture !== this._currentGesture) {
      this._currentGesture = gesture;
      this.onGesture(gesture);
    }
  }

  /**
   * 从手部关键点识别手势
   * @param {Array} landmarks - 21个手部关键点
   * @returns {string} 手势名称
   * @private
   */
  _detectGesture(landmarks) {
    // landmarks: 21 points
    // 0=wrist, 1-4=thumb, 5-8=index, 9-12=middle, 13-16=ring, 17-20=pinky
    const wrist = landmarks[0];
    const thumbTip = landmarks[4];
    const thumbMcp = landmarks[2];
    const indexTip = landmarks[8];
    const indexPip = landmarks[6];
    const indexMcp = landmarks[5];
    const middleTip = landmarks[12];
    const middlePip = landmarks[10];
    const middleMcp = landmarks[9];
    const ringTip = landmarks[16];
    const ringPip = landmarks[14];
    const pinkyTip = landmarks[20];
    const pinkyPip = landmarks[18];

    const dist = (a, b) => Math.hypot(a.x - b.x, a.y - b.y);

    // 判断手指是否伸直: 指尖到手腕的距离 > PIP关节到手腕的距离 * 系数
    const indexExtended = dist(wrist, indexTip) > dist(wrist, indexPip) * 1.15;
    const middleExtended = dist(wrist, middleTip) > dist(wrist, middlePip) * 1.15;
    const ringExtended = dist(wrist, ringTip) > dist(wrist, ringPip) * 1.15;
    const pinkyExtended = dist(wrist, pinkyTip) > dist(wrist, pinkyPip) * 1.15;

    const extendedCount = [indexExtended, middleExtended, ringExtended, pinkyExtended].filter(Boolean).length;

    // 点赞: 拇指伸直且其他四指弯曲
    const thumbExtended = dist(wrist, thumbTip) > dist(wrist, thumbMcp) * 1.2;
    const thumbPointingUp = thumbTip.y < wrist.y - 0.08;
    if (thumbExtended && thumbPointingUp && extendedCount === 0) {
      return 'thumbs_up';
    }

    // 握拳: 四指都弯曲
    if (extendedCount === 0) {
      return 'fist';
    }

    // 张开手掌: 至少3根手指伸直
    if (extendedCount >= 3) {
      // 判断手掌倾斜方向
      const tilt = middleMcp.x - wrist.x;
      if (tilt < -0.06) {
        return 'tilt_left';
      } else if (tilt > 0.06) {
        return 'tilt_right';
      }
      return 'open';
    }

    // 剪刀手: 食指+中指伸直，无名指+小指弯曲
    if (indexExtended && middleExtended && !ringExtended && !pinkyExtended) {
      return 'peace';
    }

    // 三指: 食指+中指+无名指伸直，小指弯曲
    if (indexExtended && middleExtended && ringExtended && !pinkyExtended) {
      return 'three';
    }

    // 单指: 只有食指伸直
    if (indexExtended && !middleExtended && !ringExtended && !pinkyExtended) {
      return 'point';
    }

    return 'unknown';
  }

  /**
   * 获取手势对应的 emoji
   * @param {string} gesture
   * @returns {string}
   */
  static getGestureEmoji(gesture) {
    const map = {
      fist: '👊',
      open: '✋',
      tilt_left: '👈',
      tilt_right: '👉',
      peace: '✌️',
      three: '🤟',
      thumbs_up: '👍',
      point: '👆',
      none: '👋',
      unknown: '❓',
    };
    return map[gesture] || '❓';
  }

  /**
   * 获取手势的中文名称
   * @param {string} gesture
   * @returns {string}
   */
  static getGestureName(gesture) {
    const map = {
      fist: '握拳（前进）',
      open: '张开手掌（停止）',
      tilt_left: '左倾（左转）',
      tilt_right: '右倾（右转）',
      peace: '剪刀手（道具1）',
      three: '三指（道具2）',
      thumbs_up: '点赞（加速）',
      point: '单指',
      none: '未检测到手',
      unknown: '未知手势',
    };
    return map[gesture] || '未知手势';
  }
}

// 导出到全局
if (typeof window !== 'undefined') {
  window.GestureController = GestureController;
}
