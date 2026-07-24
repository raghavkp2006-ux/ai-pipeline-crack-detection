import React, { useEffect } from 'react';
import { View, Text, StyleSheet, Image, TouchableOpacity, ScrollView } from 'react-native';
import { RouteProp } from '@react-navigation/native';
import { NativeStackNavigationProp } from '@react-navigation/native-stack';
import AsyncStorage from '@react-native-async-storage/async-storage';
import { RootStackParamList, HistoryItem } from '../types';
import { CONFIG } from '../config';

type ResultScreenRouteProp = RouteProp<RootStackParamList, 'ResultScreen'>;
type Props = {
  route: ResultScreenRouteProp;
  navigation: NativeStackNavigationProp<RootStackParamList, 'ResultScreen'>;
};

export default function ResultScreen({ route, navigation }: Props) {
  const { imageUri, defects, timestamp } = route.params;

  useEffect(() => {
    // Save to history on mount
    saveToHistory();
  }, []);

  const saveToHistory = async () => {
    try {
      const newItem: HistoryItem = {
        id: timestamp.toString(),
        imageUri,
        defects,
        timestamp,
      };
      const existing = await AsyncStorage.getItem('history');
      let history: HistoryItem[] = existing ? JSON.parse(existing) : [];
      history = [newItem, ...history];
      await AsyncStorage.setItem('history', JSON.stringify(history));
    } catch (e) {
      console.error("Failed to save history", e);
    }
  };

  const hasCracks = defects.length > 0;
  const highestConfidence = hasCracks 
    ? Math.max(...defects.map(d => d.confidence_pct)) 
    : 100;
  
  let severity = "Safe";
  let severityColor = CONFIG.theme.colors.accentGreen;
  
  if (hasCracks) {
    if (highestConfidence > 80) {
      severity = "High Risk";
      severityColor = CONFIG.theme.colors.accentRed;
    } else if (highestConfidence > 50) {
      severity = "Medium Risk";
      severityColor = CONFIG.theme.colors.accentAmber;
    } else {
      severity = "Low Risk";
      severityColor = "#eab308"; // yellow
    }
  }

  return (
    <ScrollView style={styles.container} contentContainerStyle={styles.content}>
      <Text style={styles.header}>Analysis Complete</Text>
      
      <View style={[styles.badge, { backgroundColor: hasCracks ? CONFIG.theme.colors.accentRed + '33' : CONFIG.theme.colors.accentGreen + '33' }]}>
        <Text style={[styles.badgeText, { color: hasCracks ? CONFIG.theme.colors.accentRed : CONFIG.theme.colors.accentGreen }]}>
          {hasCracks ? "DEFECT DETECTED" : "NO CRACKS DETECTED"}
        </Text>
      </View>

      <Image source={{ uri: imageUri }} style={styles.image} resizeMode="contain" />

      <View style={styles.statsCard}>
        <View style={styles.statRow}>
          <Text style={styles.statLabel}>Confidence:</Text>
          <Text style={styles.statValue}>{highestConfidence.toFixed(1)}%</Text>
        </View>
        
        {/* Simple Linear Gauge */}
        <View style={styles.gaugeBackground}>
          <View style={[styles.gaugeFill, { width: `${highestConfidence}%`, backgroundColor: severityColor }]} />
        </View>

        <View style={styles.statRow}>
          <Text style={styles.statLabel}>Severity:</Text>
          <Text style={[styles.statValue, { color: severityColor }]}>{severity}</Text>
        </View>
        <View style={styles.statRow}>
          <Text style={styles.statLabel}>Defects Found:</Text>
          <Text style={styles.statValue}>{defects.length}</Text>
        </View>
        
        {defects.map((d, i) => (
          <View key={i} style={styles.defectDetail}>
            <Text style={styles.defectText}>- {d.label} ({Math.max(d.physical_size_cm.width, d.physical_size_cm.height)}cm)</Text>
          </View>
        ))}
        
        <Text style={styles.timestamp}>{new Date(timestamp).toLocaleString()}</Text>
      </View>

      <TouchableOpacity style={styles.backButton} onPress={() => navigation.goBack()}>
        <Text style={styles.backButtonText}>Analyze Another</Text>
      </TouchableOpacity>
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: CONFIG.theme.colors.background,
  },
  content: {
    padding: 20,
    alignItems: 'center',
  },
  header: {
    fontSize: 24,
    fontWeight: 'bold',
    color: CONFIG.theme.colors.text,
    marginBottom: 15,
  },
  badge: {
    paddingHorizontal: 20,
    paddingVertical: 10,
    borderRadius: 20,
    marginBottom: 20,
  },
  badgeText: {
    fontSize: 16,
    fontWeight: '900',
  },
  image: {
    width: '100%',
    height: 300,
    borderRadius: 12,
    borderWidth: 1,
    borderColor: CONFIG.theme.colors.border,
    marginBottom: 20,
  },
  statsCard: {
    width: '100%',
    backgroundColor: CONFIG.theme.colors.surface,
    padding: 20,
    borderRadius: 16,
    borderWidth: 1,
    borderColor: CONFIG.theme.colors.border,
    marginBottom: 30,
  },
  statRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    marginBottom: 10,
    alignItems: 'center',
  },
  statLabel: {
    color: CONFIG.theme.colors.textMuted,
    fontSize: 16,
  },
  statValue: {
    color: CONFIG.theme.colors.text,
    fontSize: 18,
    fontWeight: 'bold',
  },
  gaugeBackground: {
    width: '100%',
    height: 12,
    backgroundColor: CONFIG.theme.colors.surfaceHover,
    borderRadius: 6,
    marginBottom: 20,
    overflow: 'hidden',
  },
  gaugeFill: {
    height: '100%',
    borderRadius: 6,
  },
  defectDetail: {
    marginTop: 5,
    paddingLeft: 10,
  },
  defectText: {
    color: CONFIG.theme.colors.textMuted,
    fontSize: 14,
  },
  timestamp: {
    color: CONFIG.theme.colors.primary,
    fontSize: 12,
    marginTop: 20,
    textAlign: 'right',
  },
  backButton: {
    width: '100%',
    backgroundColor: CONFIG.theme.colors.surfaceHover,
    padding: 16,
    borderRadius: 12,
    alignItems: 'center',
    borderWidth: 1,
    borderColor: CONFIG.theme.colors.border,
  },
  backButtonText: {
    color: CONFIG.theme.colors.text,
    fontWeight: 'bold',
    fontSize: 16,
  },
});
