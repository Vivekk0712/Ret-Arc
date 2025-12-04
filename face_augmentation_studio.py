"""
Face Augmentation Studio - Complete 2D + 3D Augmentation Tool
Interactive Streamlit app for generating training datasets with full control.
"""

import streamlit as st
import cv2
import numpy as np
import tempfile
import os
import zipfile
import io
from datetime import datetime
import albumentations as A

# Try to import InsightFace
try:
    from insightface.app import FaceAnalysis
    INSIGHTFACE_AVAILABLE = True
except ImportError:
    INSIGHTFACE_AVAILABLE = False
    st.error("⚠️ InsightFace not installed. 3D augmentation will be disabled.")
    st.info("Install with: pip install insightface")

# Page config
st.set_page_config(
    page_title="Face Augmentation Studio",
    page_icon="🎨",
    layout="wide"
)

# Custom CSS
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        text-align: center;
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin-bottom: 1rem;
    }
    .stat-box {
        padding: 1rem;
        border-radius: 8px;
        background: #f0f2f6;
        text-align: center;
    }
    .stat-number {
        font-size: 2rem;
        font-weight: bold;
        color: #667eea;
    }
    .stat-label {
        font-size: 0.9rem;
        color: #666;
    }
</style>
""", unsafe_allow_html=True)

# Title
st.markdown('<div class="main-header">🎨 Face Augmentation Studio</div>', unsafe_allow_html=True)
st.markdown("**Generate high-quality training datasets with 2D & 3D augmentations**")

# Initialize session state
if 'face_app' not in st.session_state and INSIGHTFACE_AVAILABLE:
    with st.spinner("Initializing face detection model..."):
        st.session_state.face_app = FaceAnalysis(name='buffalo_l')
        st.session_state.face_app.prepare(ctx_id=-1, det_size=(640, 640))

# Sidebar - Configuration
st.sidebar.header("⚙️ Configuration")

# Student name
student_name = st.sidebar.text_input(
    "Student Name",
    placeholder="e.g., John Doe",
    help="Name for organizing the output dataset"
)

# File uploader
uploaded_files = st.sidebar.file_uploader(
    "Upload Face Images",
    type=["jpg", "jpeg", "png"],
    accept_multiple_files=True,
    help="Upload 3-5 images with different angles"
)

st.sidebar.markdown("---")

# Augmentation settings
st.sidebar.subheader("🎯 Augmentation Settings")

# Tabs for different augmentation types
aug_type = st.sidebar.radio(
    "Augmentation Type",
    ["2D Only", "3D Only", "2D + 3D Combined"],
    help="Choose augmentation strategy"
)

# 2D Augmentation settings
if aug_type in ["2D Only", "2D + 3D Combined"]:
    st.sidebar.markdown("**2D Augmentations**")
    num_2d = st.sidebar.slider(
        "Number of 2D variations",
        min_value=3,
        max_value=20,
        value=5,
        help="Lighting, blur, noise variations (5 recommended)"
    )
    
    enable_brightness = st.sidebar.checkbox("Brightness/Contrast", value=True)
    enable_blur = st.sidebar.checkbox("Gaussian Blur (slight)", value=False, 
                                      help="⚠️ May reduce sharpness - disable for clearer images")
    enable_noise = st.sidebar.checkbox("Gaussian Noise", value=True)
    enable_gamma = st.sidebar.checkbox("Gamma Correction", value=True)
    enable_hue = st.sidebar.checkbox("Hue/Saturation", value=False)

# 3D Augmentation settings
if aug_type in ["3D Only", "2D + 3D Combined"] and INSIGHTFACE_AVAILABLE:
    st.sidebar.markdown("**3D Rotations**")
    
    # Yaw (left-right)
    yaw_range = st.sidebar.slider(
        "Yaw Range (left-right)",
        min_value=0,
        max_value=50,
        value=30,
        help="Maximum rotation angle left/right (±30° recommended for classroom)"
    )
    yaw_step = st.sidebar.slider(
        "Yaw Step",
        min_value=10,
        max_value=20,
        value=15,
        help="Angle increment (15° = 5 angles, 20° = 3 angles)"
    )
    
    # Pitch (up-down)
    pitch_range = st.sidebar.slider(
        "Pitch Range (up-down)",
        min_value=0,
        max_value=25,
        value=15,
        help="Maximum rotation angle up/down (±15° recommended)"
    )
    pitch_step = st.sidebar.slider(
        "Pitch Step",
        min_value=10,
        max_value=20,
        value=15,
        help="Angle increment (15° = 3 angles)"
    )
    
    # Quality info
    st.sidebar.info(f"💡 **Quality Tips:**\n"
                   f"- Yaw ±30°: Realistic side views\n"
                   f"- Pitch ±15°: Natural head tilt\n"
                   f"- Smaller steps = more images\n"
                   f"- Current: {len(list(range(-yaw_range, yaw_range + 1, yaw_step)))} yaw × "
                   f"{len(list(range(-pitch_range, pitch_range + 1, pitch_step)))} pitch = "
                   f"{len(list(range(-yaw_range, yaw_range + 1, yaw_step))) * len(list(range(-pitch_range, pitch_range + 1, pitch_step)))} 3D images")
else:
    # Set default values if 3D is not enabled
    yaw_range = 30
    yaw_step = 15
    pitch_range = 15
    pitch_step = 15

st.sidebar.markdown("---")

# Generate button
generate_button = st.sidebar.button(
    "🚀 Generate Dataset",
    type="primary",
    disabled=not (uploaded_files and student_name)
)

# Main content area
if not uploaded_files or not student_name:
    # Instructions
    st.info("👈 Upload images and configure settings in the sidebar to get started")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.markdown("### 📸 Step 1: Upload")
        st.markdown("""
        - Upload 3-5 face images
        - Different angles recommended
        - Clear, well-lit photos
        """)
    
    with col2:
        st.markdown("### ⚙️ Step 2: Configure")
        st.markdown("""
        - Choose augmentation type
        - Adjust parameters
        - Preview settings
        """)
    
    with col3:
        st.markdown("### 💾 Step 3: Download")
        st.markdown("""
        - Generate dataset
        - Download ZIP file
        - Use for training
        """)
    
    st.markdown("---")
    
    # Feature comparison
    st.markdown("### 🎯 Augmentation Types")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.markdown("**2D Only**")
        st.markdown("✅ Fast generation")
        st.markdown("✅ Lighting variations")
        st.markdown("✅ Quality variations")
        st.markdown("⚠️ Same pose")
    
    with col2:
        st.markdown("**3D Only**")
        st.markdown("✅ Pose variations")
        st.markdown("✅ Multi-angle views")
        st.markdown("✅ Realistic rotations")
        st.markdown("⚠️ Same lighting")
    
    with col3:
        st.markdown("**2D + 3D Combined**")
        st.markdown("✅ Best accuracy")
        st.markdown("✅ Maximum diversity")
        st.markdown("✅ Robust training")
        st.markdown("✅ Recommended")

else:
    # Preview uploaded images
    st.subheader("📸 Uploaded Images")
    cols = st.columns(min(len(uploaded_files), 5))
    for idx, uploaded_file in enumerate(uploaded_files):
        with cols[idx % 5]:
            image_data = np.frombuffer(uploaded_file.read(), np.uint8)
            image = cv2.imdecode(image_data, cv2.IMREAD_COLOR)
            image_rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
            st.image(image_rgb, caption=uploaded_file.name)
            uploaded_file.seek(0)  # Reset file pointer
    
    # Calculate expected output
    st.markdown("---")
    st.subheader("📊 Expected Output")
    
    num_input = len(uploaded_files)
    
    if aug_type == "2D Only":
        expected_per_image = 1 + num_2d  # Original + 2D variations
        breakdown = f"1 original + {num_2d} 2D variations"
        breakdown_detail = f"""
        **Per Image:**
        - 1 original aligned face
        - {num_2d} 2D augmented versions
        - **Total: {expected_per_image} images**
        """
    elif aug_type == "3D Only":
        yaw_angles = list(range(-yaw_range, yaw_range + 1, yaw_step))
        pitch_angles = list(range(-pitch_range, pitch_range + 1, pitch_step))
        num_3d = len(yaw_angles) * len(pitch_angles)
        expected_per_image = num_3d
        breakdown = f"{len(yaw_angles)} yaw × {len(pitch_angles)} pitch = {num_3d} 3D rotations"
        breakdown_detail = f"""
        **Per Image:**
        - {len(yaw_angles)} yaw angles: {', '.join([f'{a}°' for a in yaw_angles])}
        - {len(pitch_angles)} pitch angles: {', '.join([f'{a}°' for a in pitch_angles])}
        - **Total: {num_3d} 3D rotated images**
        """
    else:  # Combined
        yaw_angles = list(range(-yaw_range, yaw_range + 1, yaw_step))
        pitch_angles = list(range(-pitch_range, pitch_range + 1, pitch_step))
        num_3d = len(yaw_angles) * len(pitch_angles)
        num_combined = 6  # 3 selected angles × 2 variations each
        expected_per_image = num_3d + num_2d + num_combined + 1  # +1 for original
        breakdown = f"{num_3d} 3D + {num_2d} 2D + {num_combined} combined + 1 original"
        breakdown_detail = f"""
        **Per Image:**
        - 1 original aligned face
        - {num_3d} 3D rotations ({len(yaw_angles)} yaw × {len(pitch_angles)} pitch)
        - {num_2d} 2D augmentations
        - {num_combined} combined 3D+2D (3 angles × 2 variations)
        - **Total: {expected_per_image} images**
        """
    
    total_expected = num_input * expected_per_image
    
    # Show detailed breakdown
    st.info(breakdown_detail)
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.markdown('<div class="stat-box">', unsafe_allow_html=True)
        st.markdown(f'<div class="stat-number">{num_input}</div>', unsafe_allow_html=True)
        st.markdown('<div class="stat-label">Input Images</div>', unsafe_allow_html=True)
        st.markdown('</div>', unsafe_allow_html=True)
    
    with col2:
        st.markdown('<div class="stat-box">', unsafe_allow_html=True)
        st.markdown(f'<div class="stat-number">{expected_per_image}</div>', unsafe_allow_html=True)
        st.markdown('<div class="stat-label">Per Image</div>', unsafe_allow_html=True)
        st.markdown('</div>', unsafe_allow_html=True)
    
    with col3:
        st.markdown('<div class="stat-box">', unsafe_allow_html=True)
        st.markdown(f'<div class="stat-number">{total_expected}</div>', unsafe_allow_html=True)
        st.markdown('<div class="stat-label">Total Output</div>', unsafe_allow_html=True)
        st.markdown('</div>', unsafe_allow_html=True)
    
    with col4:
        st.markdown('<div class="stat-box">', unsafe_allow_html=True)
        est_time = (total_expected * 0.1) / 60  # Rough estimate
        st.markdown(f'<div class="stat-number">{est_time:.1f}m</div>', unsafe_allow_html=True)
        st.markdown('<div class="stat-label">Est. Time</div>', unsafe_allow_html=True)
        st.markdown('</div>', unsafe_allow_html=True)

# Generation logic
if generate_button:
    # Helper functions
    def generate_rotation_matrix(yaw, pitch, roll=0):
        """Generate 3D rotation matrix"""
        yaw = np.radians(yaw)
        pitch = np.radians(pitch)
        roll = np.radians(roll)
        
        Rx = np.array([[1, 0, 0], [0, np.cos(pitch), -np.sin(pitch)], [0, np.sin(pitch), np.cos(pitch)]])
        Ry = np.array([[np.cos(yaw), 0, np.sin(yaw)], [0, 1, 0], [-np.sin(yaw), 0, np.cos(yaw)]])
        Rz = np.array([[np.cos(roll), -np.sin(roll), 0], [np.sin(roll), np.cos(roll), 0], [0, 0, 1]])
        
        return Rz @ Ry @ Rx
    
    def rotate_face_3d(image, yaw, pitch, roll=0):
        """
        Apply high-quality 3D rotation using perspective transform.
        
        Args:
            image: Input face image (112x112)
            yaw: Rotation around Y-axis (left-right), in degrees
            pitch: Rotation around X-axis (up-down), in degrees
            roll: Rotation around Z-axis (tilt), in degrees
        
        Returns:
            Rotated face image with improved quality
        """
        h, w = image.shape[:2]
        
        # Define 3D points of face plane (centered at origin)
        face_3d = np.float32([
            [-w/2, -h/2, 0],  # Top-left
            [w/2, -h/2, 0],   # Top-right
            [w/2, h/2, 0],    # Bottom-right
            [-w/2, h/2, 0]    # Bottom-left
        ])
        
        # Apply 3D rotation
        rotation_matrix = generate_rotation_matrix(yaw, pitch, roll)
        rotated_3d = face_3d @ rotation_matrix.T
        
        # Camera parameters for perspective projection
        # Adjust focal length based on rotation angle for better quality
        angle_magnitude = np.sqrt(yaw**2 + pitch**2)
        focal_length = w * (1.2 + angle_magnitude / 100)  # Dynamic focal length
        
        # Add depth offset
        rotated_3d[:, 2] += focal_length
        
        # Project 3D points to 2D with perspective
        projected_2d = []
        for point in rotated_3d:
            # Perspective projection
            x = (point[0] * focal_length / point[2]) + w/2
            y = (point[1] * focal_length / point[2]) + h/2
            projected_2d.append([x, y])
        
        projected_2d = np.float32(projected_2d)
        original_corners = np.float32([[0, 0], [w, 0], [w, h], [0, h]])
        
        # Get perspective transform matrix
        M = cv2.getPerspectiveTransform(original_corners, projected_2d)
        
        # Apply transform with high-quality interpolation
        rotated = cv2.warpPerspective(
            image, M, (w, h),
            flags=cv2.INTER_CUBIC,  # High-quality interpolation
            borderMode=cv2.BORDER_REPLICATE
        )
        
        # Preserve brightness - calculate mean before and after
        original_mean = np.mean(image)
        rotated_mean = np.mean(rotated)
        
        # Adjust brightness if it changed significantly
        if abs(original_mean - rotated_mean) > 5:
            brightness_factor = original_mean / (rotated_mean + 1e-6)
            rotated = np.clip(rotated * brightness_factor, 0, 255).astype(np.uint8)
        
        # Apply gentle sharpening to restore edges after perspective transform
        # This is CRITICAL to prevent blur from interpolation
        if angle_magnitude > 5:  # Apply for any significant rotation
            sharpen_kernel = np.array([[0, -1, 0],
                                      [-1, 5, -1],
                                      [0, -1, 0]], dtype=np.float32)
            rotated = cv2.filter2D(rotated, -1, sharpen_kernel)
            rotated = np.clip(rotated, 0, 255).astype(np.uint8)
        
        return rotated
    
    # Build 2D augmentation pipeline (optimized for quality - NO BLUR!)
    transforms = []
    if aug_type in ["2D Only", "2D + 3D Combined"]:
        if enable_brightness:
            transforms.append(A.RandomBrightnessContrast(brightness_limit=0.15, contrast_limit=0.15, p=0.7))
        if enable_blur:
            # DISABLED - blur on small faces causes quality loss
            # Only enable if user explicitly wants it
            pass  # transforms.append(A.GaussianBlur(blur_limit=(3, 3), p=0.1))
        if enable_noise:
            # Minimal noise for realism
            transforms.append(A.GaussNoise(var_limit=(3, 8), p=0.2))
        if enable_gamma:
            transforms.append(A.RandomGamma(gamma_limit=(90, 110), p=0.3))
        if enable_hue:
            transforms.append(A.HueSaturationValue(hue_shift_limit=5, sat_shift_limit=10, val_shift_limit=5, p=0.2))
    
    transform_2d = A.Compose(transforms) if transforms else None
    
    # Sharpening kernel for post-3D rotation quality enhancement
    sharpen_kernel = np.array([[0, -1, 0],
                               [-1, 5, -1],
                               [0, -1, 0]], dtype=np.float32)
    
    # Helper function to downscale to 112x112 for ArcFace compatibility
    def prepare_for_training(img):
        """Downscale from 256x256 to 112x112 using high-quality interpolation"""
        return cv2.resize(img, (112, 112), interpolation=cv2.INTER_AREA)
    
    # Progress tracking
    st.markdown("---")
    st.subheader("🔄 Generating Dataset...")
    
    progress_bar = st.progress(0)
    status_text = st.empty()
    
    # Create temp directory
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_dir = os.path.join(tempfile.gettempdir(), f"{student_name}_{timestamp}")
    os.makedirs(output_dir, exist_ok=True)
    
    zip_buffer = io.BytesIO()
    total_generated = 0
    
    with zipfile.ZipFile(zip_buffer, "w") as zipf:
        for file_idx, uploaded_file in enumerate(uploaded_files):
            # Read image
            image_data = np.frombuffer(uploaded_file.read(), np.uint8)
            image = cv2.imdecode(image_data, cv2.IMREAD_COLOR)
            base_name = os.path.splitext(uploaded_file.name)[0]
            
            # Detect and align face
            if INSIGHTFACE_AVAILABLE and aug_type in ["3D Only", "2D + 3D Combined"]:
                status_text.text(f"Detecting face in {uploaded_file.name}...")
                faces = st.session_state.face_app.get(image)
                
                if len(faces) == 0:
                    st.warning(f"⚠️ No face detected in {uploaded_file.name}, skipping...")
                    continue
                
                face = faces[0]
                if hasattr(face, 'normed') and face.normed is not None:
                    aligned_face = face.normed
                    # Upscale to 256x256 for better augmentation quality
                    aligned_face = cv2.resize(aligned_face, (256, 256), interpolation=cv2.INTER_CUBIC)
                else:
                    bbox = face.bbox.astype(int)
                    aligned_face = image[bbox[1]:bbox[3], bbox[0]:bbox[2]]
                    # Resize to 256x256 for augmentation (not 112x112)
                    aligned_face = cv2.resize(aligned_face, (256, 256), interpolation=cv2.INTER_CUBIC)
            else:
                # Use original image for 2D only - also at 256x256
                aligned_face = cv2.resize(image, (256, 256), interpolation=cv2.INTER_CUBIC)
            
            # Save original (downscale to 112x112 for training)
            file_name = f"{base_name}_original.jpg"
            save_path = os.path.join(output_dir, file_name)
            final_image = prepare_for_training(aligned_face)
            cv2.imwrite(save_path, final_image)
            zipf.write(save_path, f"{student_name}/{file_name}")
            total_generated += 1
            
            # Generate augmentations based on type
            if aug_type == "2D Only":
                # 2D augmentations only
                status_text.text(f"Generating 2D augmentations for {uploaded_file.name}...")
                for i in range(num_2d):
                    if transform_2d:
                        augmented = transform_2d(image=aligned_face)['image']
                        file_name = f"{base_name}_2d_{i:03d}.jpg"
                        save_path = os.path.join(output_dir, file_name)
                        final_image = prepare_for_training(augmented)
                        cv2.imwrite(save_path, final_image)
                        zipf.write(save_path, f"{student_name}/{file_name}")
                        total_generated += 1
            
            elif aug_type == "3D Only":
                # 3D rotations only
                status_text.text(f"Generating 3D rotations for {uploaded_file.name}...")
                yaw_angles = list(range(-yaw_range, yaw_range + 1, yaw_step))
                pitch_angles = list(range(-pitch_range, pitch_range + 1, pitch_step))
                
                for yaw in yaw_angles:
                    for pitch in pitch_angles:
                        if yaw == 0 and pitch == 0:
                            continue
                        
                        rotated = rotate_face_3d(aligned_face, yaw, pitch)
                        file_name = f"{base_name}_3d_y{yaw:+03d}_p{pitch:+03d}.jpg"
                        save_path = os.path.join(output_dir, file_name)
                        final_image = prepare_for_training(rotated); cv2.imwrite(save_path, final_image)
                        zipf.write(save_path, f"{student_name}/{file_name}")
                        total_generated += 1
            
            else:  # Combined
                # 3D rotations
                status_text.text(f"Generating 3D rotations for {uploaded_file.name}...")
                yaw_angles = list(range(-yaw_range, yaw_range + 1, yaw_step))
                pitch_angles = list(range(-pitch_range, pitch_range + 1, pitch_step))
                
                for yaw in yaw_angles:
                    for pitch in pitch_angles:
                        if yaw == 0 and pitch == 0:
                            continue
                        
                        rotated = rotate_face_3d(aligned_face, yaw, pitch)
                        file_name = f"{base_name}_3d_y{yaw:+03d}_p{pitch:+03d}.jpg"
                        save_path = os.path.join(output_dir, file_name)
                        final_image = prepare_for_training(rotated); cv2.imwrite(save_path, final_image)
                        zipf.write(save_path, f"{student_name}/{file_name}")
                        total_generated += 1
                
                # 2D augmentations
                status_text.text(f"Generating 2D augmentations for {uploaded_file.name}...")
                for i in range(num_2d):
                    if transform_2d:
                        augmented = transform_2d(image=aligned_face)['image']
                        file_name = f"{base_name}_2d_{i:03d}.jpg"
                        save_path = os.path.join(output_dir, file_name)
                        final_image = prepare_for_training(augmented); cv2.imwrite(save_path, final_image)
                        zipf.write(save_path, f"{student_name}/{file_name}")
                        total_generated += 1
                
                # Combined 3D+2D (reduced to 6 instead of 12)
                status_text.text(f"Generating combined augmentations for {uploaded_file.name}...")
                selected_angles = [(-20, 0), (20, 0), (0, -10)]  # Reduced from 4 to 3 angles
                for yaw, pitch in selected_angles:
                    rotated = rotate_face_3d(aligned_face, yaw, pitch)
                    for i in range(2):  # Reduced from 3 to 2 variations
                        if transform_2d:
                            augmented = transform_2d(image=rotated)['image']
                            file_name = f"{base_name}_3d2d_y{yaw:+03d}_p{pitch:+03d}_a{i}.jpg"
                            save_path = os.path.join(output_dir, file_name)
                            final_image = prepare_for_training(augmented); cv2.imwrite(save_path, final_image)
                            zipf.write(save_path, f"{student_name}/{file_name}")
                            total_generated += 1
            
            # Update progress
            progress = (file_idx + 1) / len(uploaded_files)
            progress_bar.progress(progress)
    
    progress_bar.progress(1.0)
    status_text.empty()
    
    # Success message
    st.success(f"✅ Dataset generated successfully!")
    st.info(f"📊 Generated {total_generated} images from {len(uploaded_files)} input images")
    
    # Download button
    zip_buffer.seek(0)
    st.download_button(
        label=f"⬇️ Download {student_name}_dataset.zip",
        data=zip_buffer.getvalue(),
        file_name=f"{student_name}_dataset_{timestamp}.zip",
        mime="application/zip",
        type="primary"
    )
    
    # Next steps
    st.markdown("---")
    st.markdown("### 📝 Next Steps")
    st.markdown(f"""
    1. Extract the ZIP file to `dataset/aligned/{student_name}/`
    2. Run training: `python backend/train.py`
    3. Test the model with classroom images
    """)

# Footer
st.markdown("---")
st.markdown("""
<div style='text-align: center; color: #666; font-size: 0.9rem;'>
    <p>💡 <strong>Tips:</strong> Use 3-5 images with different angles for best results | 
    3D augmentation recommended for limited data | 
    Combine 2D+3D for maximum accuracy</p>
</div>
""", unsafe_allow_html=True)
