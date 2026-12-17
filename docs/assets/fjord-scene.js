// Optional interactive layer for the atlas illustration. The generated map
// remains visible if WebGL or the pinned Three.js CDN module is unavailable.
const figure = document.querySelector(".atlas-figure");
const canvas = document.querySelector("#atlas-canvas");
const motionButton = document.querySelector("#scene-motion-toggle");
const familyButtons = [...document.querySelectorAll("[data-family-filter]")];
const threeUrl =
  "https://cdn.jsdelivr.net/npm/three@0.170.0/build/three.module.js";

async function mountAtlas() {
  if (!figure || !canvas || !familyButtons.length) return;

  try {
    const THREE = await import(threeUrl);
    const renderer = new THREE.WebGLRenderer({
      canvas,
      alpha: true,
      antialias: true,
      powerPreference: "low-power",
    });
    renderer.setClearColor(0x000000, 0);
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 1.7));

    const scene = new THREE.Scene();
    const camera = new THREE.PerspectiveCamera(33, 1, 0.1, 40);
    camera.position.z = 7.2;

    scene.add(new THREE.AmbientLight(0xb8dfd4, 1.35));
    const keyLight = new THREE.PointLight(0x86ead1, 14, 18);
    keyLight.position.set(-2.8, 2.5, 4);
    scene.add(keyLight);
    const warmLight = new THREE.PointLight(0xffae76, 8, 14);
    warmLight.position.set(3.2, -1.6, 2.5);
    scene.add(warmLight);

    const atlas = new THREE.Group();
    scene.add(atlas);

    const outerRing = new THREE.Mesh(
      new THREE.RingGeometry(1.34, 1.355, 128),
      new THREE.MeshBasicMaterial({
        color: 0x91e5cf,
        transparent: true,
        opacity: 0.16,
        side: THREE.DoubleSide,
      }),
    );
    outerRing.position.z = -0.32;
    atlas.add(outerRing);

    const center = new THREE.Mesh(
      new THREE.IcosahedronGeometry(0.085, 1),
      new THREE.MeshStandardMaterial({
        color: 0xe8f2d6,
        emissive: 0x8be2c8,
        emissiveIntensity: 1.1,
        roughness: 0.32,
        metalness: 0.2,
      }),
    );
    center.position.z = 0.1;
    atlas.add(center);

    const centerHalo = new THREE.Mesh(
      new THREE.TorusGeometry(0.17, 0.008, 6, 72),
      new THREE.MeshBasicMaterial({
        color: 0xffbd82,
        transparent: true,
        opacity: 0.55,
      }),
    );
    centerHalo.position.z = 0.05;
    atlas.add(centerHalo);

    const nodes = familyButtons.map((button, index) => {
      const angle = (index / familyButtons.length) * Math.PI * 2 - Math.PI / 2;
      const point = new THREE.Vector3(
        Math.cos(angle) * 1.28,
        Math.sin(angle) * 0.66,
        Math.sin(angle * 2) * 0.08,
      );
      const colorText = getComputedStyle(button)
        .getPropertyValue("--family-color")
        .trim();
      const color = new THREE.Color(colorText || "#9be5c8");
      const marker = new THREE.Group();
      marker.position.copy(point);

      const jewel = new THREE.Mesh(
        new THREE.IcosahedronGeometry(0.054, 1),
        new THREE.MeshStandardMaterial({
          color,
          emissive: color,
          emissiveIntensity: 0.75,
          roughness: 0.28,
          metalness: 0.24,
        }),
      );
      marker.add(jewel);

      const orbit = new THREE.Mesh(
        new THREE.TorusGeometry(0.105, 0.0045, 5, 36),
        new THREE.MeshBasicMaterial({
          color,
          transparent: true,
          opacity: 0.58,
        }),
      );
      marker.add(orbit);
      atlas.add(marker);

      return { point, marker, jewel, angle };
    });

    nodes.forEach((node, index) => {
      const next = nodes[(index + 1) % nodes.length];
      const midpoint = node.point.clone().add(next.point).multiplyScalar(0.5);
      midpoint.z += index % 2 ? 0.2 : -0.1;
      const curve = new THREE.QuadraticBezierCurve3(
        node.point,
        midpoint,
        next.point,
      );
      const geometry = new THREE.BufferGeometry().setFromPoints(
        curve.getPoints(24),
      );
      const material = new THREE.LineBasicMaterial({
        color: index % 3 === 0 ? 0xffbd82 : 0x8bdcc7,
        transparent: true,
        opacity: 0.25,
      });
      atlas.add(new THREE.Line(geometry, material));
    });

    const motePositions = [];
    let random = 81231;
    const seeded = () => {
      random = (random * 16807) % 2147483647;
      return (random - 1) / 2147483646;
    };
    for (let index = 0; index < 100; index += 1) {
      motePositions.push(
        (seeded() - 0.5) * 4.6,
        (seeded() - 0.5) * 2.05,
        -0.45 + seeded() * 0.2,
      );
    }
    const moteGeometry = new THREE.BufferGeometry();
    moteGeometry.setAttribute(
      "position",
      new THREE.Float32BufferAttribute(motePositions, 3),
    );
    const motes = new THREE.Points(
      moteGeometry,
      new THREE.PointsMaterial({
        color: 0xc2ead8,
        size: 0.012,
        transparent: true,
        opacity: 0.48,
        sizeAttenuation: true,
      }),
    );
    atlas.add(motes);

    let reducedMotion = window.matchMedia(
      "(prefers-reduced-motion: reduce)",
    ).matches;
    let playing = !reducedMotion;
    let visible = false;
    let frameId = 0;
    let lastTime = 0;
    let dragging = false;
    let pointer = null;
    let targetX = -0.08;
    let targetY = 0;

    function resize() {
      const bounds = figure.getBoundingClientRect();
      const width = Math.max(1, Math.floor(bounds.width));
      const height = Math.max(1, Math.floor(bounds.height));
      renderer.setSize(width, height, false);
      camera.aspect = width / height;
      camera.updateProjectionMatrix();
      renderer.render(scene, camera);
    }

    function render(time = 0) {
      const elapsed = time * 0.001;
      const delta = Math.min(0.05, (time - lastTime) * 0.001 || 0);
      lastTime = time;
      if (playing) {
      atlas.rotation.y += delta * 0.045;
      atlas.rotation.x += (targetX - atlas.rotation.x) * 0.035;
      atlas.rotation.y += (targetY + elapsed * 0.025 - atlas.rotation.y) * 0.035;
        centerHalo.rotation.z = elapsed * 0.25;
        nodes.forEach((node, index) => {
          node.marker.position.z =
            node.point.z + Math.sin(elapsed * 0.8 + index * 0.7) * 0.028;
          const pulse = 1 + Math.sin(elapsed * 1.15 + index) * 0.1;
          node.jewel.scale.setScalar(pulse);
        });
      }
      renderer.render(scene, camera);
      if (visible && playing) frameId = requestAnimationFrame(render);
    }

    function start() {
      if (!visible || !playing || frameId) return;
      lastTime = performance.now();
      frameId = requestAnimationFrame(render);
    }

    function stop() {
      if (frameId) cancelAnimationFrame(frameId);
      frameId = 0;
      renderer.render(scene, camera);
    }

    function updateMotionButton() {
      motionButton.hidden = false;
      motionButton.textContent = playing ? "Pause orbit" : "Resume orbit";
      motionButton.setAttribute("aria-pressed", String(playing));
    }

    motionButton.addEventListener("click", () => {
      playing = !playing;
      updateMotionButton();
      if (playing) start();
      else stop();
    });

    figure.addEventListener("pointerdown", (event) => {
      if (event.target === motionButton || event.button !== 0) return;
      dragging = true;
      pointer = { x: event.clientX, y: event.clientY };
      figure.setPointerCapture(event.pointerId);
    });
    figure.addEventListener("pointermove", (event) => {
      if (!dragging || !pointer) return;
      const dx = event.clientX - pointer.x;
      const dy = event.clientY - pointer.y;
      targetY += dx * 0.002;
      targetX = Math.max(-0.3, Math.min(0.3, targetX + dy * 0.0015));
      pointer = { x: event.clientX, y: event.clientY };
      if (!playing) {
        atlas.rotation.x = targetX;
        atlas.rotation.y = targetY;
        renderer.render(scene, camera);
      }
    });
    const finishDrag = () => {
      dragging = false;
      pointer = null;
    };
    figure.addEventListener("pointerup", finishDrag);
    figure.addEventListener("pointercancel", finishDrag);

    const visibility = new IntersectionObserver(([entry]) => {
      visible = entry.isIntersecting;
      if (visible) {
        renderer.render(scene, camera);
        start();
      } else {
        stop();
      }
    });
    visibility.observe(figure);
    document.addEventListener("visibilitychange", () => {
      if (document.hidden) stop();
      else start();
    });

    const resizeObserver = new ResizeObserver(resize);
    resizeObserver.observe(figure);
    if (typeof reducedMotion === "boolean") {
      const motionPreference = window.matchMedia(
        "(prefers-reduced-motion: reduce)",
      );
      motionPreference.addEventListener?.("change", (event) => {
        reducedMotion = event.matches;
        if (reducedMotion) {
          playing = false;
          stop();
        }
        updateMotionButton();
      });
    }

    resize();
    figure.classList.add("scene-live");
    updateMotionButton();
    renderer.render(scene, camera);
  } catch {
    // Leave the labelled, generated atlas as a complete static fallback.
    canvas.hidden = true;
  }
}

mountAtlas();
