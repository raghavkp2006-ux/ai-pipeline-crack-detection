import React, { useState } from 'react';
import { View, Text, StyleSheet, TouchableOpacity, Image, ActivityIndicator, Alert } from 'react-native';
import * as ImagePicker from 'expo-image-picker';
import { NativeStackNavigationProp } from '@react-navigation/native-stack';
import { RootStackParamList } from '../types';
import { uploadImage } from '../services/api';
import { CONFIG } from '../config';

type Props = {
  navigation: NativeStackNavigationProp<RootStackParamList, 'HomeTabs'>;
};

export default function HomeScreen({ navigation }: Props) {
  const [imageUri, setImageUri] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const pickImage = async () => {
    const result = await ImagePicker.launchImageLibraryAsync({
      mediaTypes: ImagePicker.MediaTypeOptions.Images,
      allowsEditing: false,
      quality: 1,
    });

    if (!result.canceled && result.assets && result.assets.length > 0) {
      checkQualityAndSetImage(result.assets[0].uri, result.assets[0].width, result.assets[0].height);
    }
  };

  const takePhoto = async () => {
    const { status } = await ImagePicker.requestCameraPermissionsAsync();
    if (status !== 'granted') {
      Alert.alert('Permission needed', 'Camera permission is required to take photos.');
      return;
    }

    const result = await ImagePicker.launchCameraAsync({
      allowsEditing: false,
      quality: 1,
    });

    if (!result.canceled && result.assets && result.assets.length > 0) {
      checkQualityAndSetImage(result.assets[0].uri, result.assets[0].width, result.assets[0].height);
    }
  };

  const checkQualityAndSetImage = (uri: string, width?: number, height?: number) => {
    if (width && height && (width < 300 || height < 300)) {
      Alert.alert('Low Quality Image', 'This image appears to be very low resolution. Detection may be inaccurate.', [
        { text: 'Use Anyway', onPress: () => setImageUri(uri) },
        { text: 'Cancel', style: 'cancel' }
      ]);
    } else {
      setImageUri(uri);
    }
  };

  const handleAnalyze = async () => {
    if (!imageUri) return;
    setLoading(true);
    
    try {
      const result = await uploadImage(imageUri);
      setImageUri(null); // Reset for next time
      navigation.navigate('ResultScreen', { 
        imageUri, 
        defects: result.defects,
        timestamp: Date.now()
      });
    } catch (error: any) {
      Alert.alert('Analysis Failed', error.message || 'Could not connect to backend.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <View style={styles.container}>
      <Text style={styles.title}>Pipeline Inspection</Text>
      
      <View style={styles.previewContainer}>
        {imageUri ? (
          <Image source={{ uri: imageUri }} style={styles.previewImage} resizeMode="contain" />
        ) : (
          <Text style={styles.placeholderText}>No image selected</Text>
        )}
      </View>

      <View style={styles.buttonRow}>
        <TouchableOpacity style={styles.actionButton} onPress={takePhoto} disabled={loading}>
          <Text style={styles.buttonText}>Take Photo</Text>
        </TouchableOpacity>
        <TouchableOpacity style={styles.actionButton} onPress={pickImage} disabled={loading}>
          <Text style={styles.buttonText}>Gallery</Text>
        </TouchableOpacity>
      </View>

      {imageUri && (
        <TouchableOpacity 
          style={[styles.analyzeButton, loading && styles.analyzeButtonDisabled]} 
          onPress={handleAnalyze} 
          disabled={loading}
        >
          {loading ? (
            <ActivityIndicator color="#fff" />
          ) : (
            <Text style={styles.analyzeButtonText}>Analyze Image</Text>
          )}
        </TouchableOpacity>
      )}
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: CONFIG.theme.colors.background,
    padding: 20,
    alignItems: 'center',
    justifyContent: 'center',
  },
  title: {
    fontSize: 28,
    fontWeight: 'bold',
    color: CONFIG.theme.colors.text,
    marginBottom: 30,
  },
  previewContainer: {
    width: '100%',
    height: 300,
    backgroundColor: CONFIG.theme.colors.surfaceHover,
    borderRadius: 16,
    borderWidth: 2,
    borderColor: CONFIG.theme.colors.border,
    borderStyle: 'dashed',
    alignItems: 'center',
    justifyContent: 'center',
    marginBottom: 30,
    overflow: 'hidden',
  },
  previewImage: {
    width: '100%',
    height: '100%',
  },
  placeholderText: {
    color: CONFIG.theme.colors.textMuted,
    fontSize: 16,
  },
  buttonRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    width: '100%',
    marginBottom: 20,
  },
  actionButton: {
    flex: 1,
    backgroundColor: CONFIG.theme.colors.surface,
    borderColor: CONFIG.theme.colors.border,
    borderWidth: 1,
    padding: 15,
    borderRadius: 12,
    marginHorizontal: 5,
    alignItems: 'center',
  },
  buttonText: {
    color: CONFIG.theme.colors.text,
    fontWeight: '600',
    fontSize: 16,
  },
  analyzeButton: {
    width: '100%',
    backgroundColor: CONFIG.theme.colors.accentAmber,
    padding: 18,
    borderRadius: 12,
    alignItems: 'center',
    shadowColor: CONFIG.theme.colors.accentAmber,
    shadowOffset: { width: 0, height: 4 },
    shadowOpacity: 0.3,
    shadowRadius: 8,
    elevation: 5,
  },
  analyzeButtonDisabled: {
    opacity: 0.7,
  },
  analyzeButtonText: {
    color: '#000',
    fontWeight: 'bold',
    fontSize: 18,
  },
});
